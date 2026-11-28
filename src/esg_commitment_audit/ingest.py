from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

import pdfplumber
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from lxml.etree import XMLSyntaxError
from pdfminer.pdfparser import PDFSyntaxError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from .models import DocumentBlock, IngestedDocument

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
    ".markdown",
    ".html",
    ".htm",
}
BULLET_RE = re.compile(r"^\s*(?:[■•▪◦●◆◇\uf0a7\uf0b7]|[0-9]+[.)])\s*")
MAX_DOCX_ENTRIES = 2_000
MAX_DOCX_ENTRY_BYTES = 100 * 1024 * 1024
MAX_DOCX_UNCOMPRESSED_BYTES = 256 * 1024 * 1024
MAX_DOCX_COMPRESSION_RATIO = 200
HTML_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
HTML_BLOCK_TAGS = {"p", "li"}
HTML_SKIP_TAGS = {"script", "style", "head", "noscript"}
TABLE_TARGET_LABEL_RE = re.compile(
    r"^(?:目标|目标及承诺|阶段目标|关键目标|承诺|goal|goals|target|targets)$",
    re.IGNORECASE,
)
TABLE_PROGRESS_LABEL_RE = re.compile(
    r"^(?:(?:19|20)\d{2}\s*年?\s*)?(?:进展|progress|status)$",
    re.IGNORECASE,
)


@dataclass
class _TextRegion:
    x0: float
    top: float
    x1: float
    bottom: float
    text: str
    table_role: str = "neutral"

    @property
    def center_y(self) -> float:
        return (self.top + self.bottom) / 2


@dataclass
class _HTMLPositionedText:
    top: float
    left: float
    font_size: float
    text: str


def _heading_like(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return False
    if stripped.startswith("#"):
        return True
    if stripped.casefold().startswith(
        (
            "the ",
            "this ",
            "these ",
            "those ",
            "we ",
            "our ",
            "affected ",
            "providers ",
        )
    ):
        return False
    if "goals and progress" in stripped.casefold() or "目标及承诺" in stripped:
        return True
    if stripped.casefold() in {
        "环境",
        "社会",
        "治理",
        "environment",
        "social",
        "governance",
        "environmental",
        "climate",
    }:
        return True
    if (
        len(stripped) <= 120
        and not re.search(r"[。！？!?\.]", stripped)
        and re.search(
            r"(?:报告|声明|披露|政策|白皮书|report|statement|disclosure|policy|whitepaper)",
            stripped,
            re.IGNORECASE,
        )
    ):
        return True
    if len(stripped) > 90:
        return False
    return bool(
        re.match(
            r"^(?:第[一二三四五六七八九十百\d]+[章节部分]|[一二三四五六七八九十]+、|\d+(?:\.\d+)*[、.)：])",
            stripped,
        )
    )


def _split_plain_text(text: str) -> list[str]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    result: list[str] = []
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            result.append(" ".join(buffer).strip())
            buffer.clear()

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            flush()
            continue
        if BULLET_RE.match(line):
            flush()
            buffer.append(line)
            continue
        if _heading_like(line):
            flush()
            result.append(line)
            continue
        buffer.append(line)
    flush()
    return [unit for unit in result if unit]


def _clean_html_text(parts: list[str]) -> str:
    text = " ".join(parts)
    text = text.replace("\u00a0", " ").replace("\u2003", " ")
    return re.sub(r"\s+", " ", text).strip()


def _css_px(style: str, name: str, default: float) -> float:
    match = re.search(
        rf"(?:^|;)\s*{re.escape(name)}\s*:\s*(-?\d+(?:\.\d+)?)px",
        style,
        re.IGNORECASE,
    )
    return float(match.group(1)) if match else default


def _chunk_html_paragraph(text: str, limit: int = 1200) -> list[str]:
    if len(text) <= limit:
        return [text]
    sentences = [
        item.strip()
        for item in re.split(r"(?<=[。！？!?;；])\s+|(?<=\.)\s+(?=[A-Z0-9])", text)
        if item.strip()
    ]
    chunks: list[str] = []
    buffer = ""
    for sentence in sentences or [text]:
        if len(sentence) > limit:
            if buffer:
                chunks.append(buffer)
                buffer = ""
            chunks.extend(
                sentence[index : index + limit]
                for index in range(0, len(sentence), limit)
            )
            continue
        candidate = f"{buffer} {sentence}".strip()
        if len(candidate) > limit and buffer:
            chunks.append(buffer)
            buffer = sentence
        else:
            buffer = candidate
    if buffer:
        chunks.append(buffer)
    return chunks


def _positioned_html_blocks(
    pages: dict[str, list[_HTMLPositionedText]],
    *,
    paragraph_start: int,
) -> list[DocumentBlock]:
    blocks: list[DocumentBlock] = []
    paragraph_index = paragraph_start
    current_section: str | None = None
    for page_id, entries in pages.items():
        sorted_entries = sorted(entries, key=lambda item: (item.top, item.left))
        lines: list[dict[str, float | str]] = []
        for entry in sorted_entries:
            if (
                lines
                and abs(float(lines[-1]["top"]) - entry.top) <= 2.0
            ):
                lines[-1]["text"] = (
                    f"{lines[-1]['text']} {entry.text}".strip()
                )
                lines[-1]["font_size"] = max(
                    float(lines[-1]["font_size"]),
                    entry.font_size,
                )
            else:
                lines.append(
                    {
                        "top": entry.top,
                        "text": entry.text,
                        "font_size": entry.font_size,
                    }
                )

        paragraphs: list[dict[str, float | str]] = []
        for line in lines:
            if paragraphs:
                previous_top = float(paragraphs[-1]["last_top"])
                font_size = max(
                    float(paragraphs[-1]["font_size"]),
                    float(line["font_size"]),
                )
                if float(line["top"]) - previous_top <= max(10.0, font_size * 1.65):
                    paragraphs[-1]["text"] = (
                        f"{paragraphs[-1]['text']} {line['text']}".strip()
                    )
                    paragraphs[-1]["last_top"] = float(line["top"])
                    paragraphs[-1]["font_size"] = font_size
                    continue
            paragraphs.append(
                {
                    "text": line["text"],
                    "last_top": float(line["top"]),
                    "font_size": float(line["font_size"]),
                }
            )

        page_match = re.search(r"(\d+)$", page_id)
        page_number = int(page_match.group(1)) if page_match else None
        for paragraph in paragraphs:
            for chunk in _chunk_html_paragraph(str(paragraph["text"])):
                paragraph_index += 1
                is_heading = _heading_like(chunk)
                if is_heading:
                    current_section = chunk.lstrip("#").strip()
                blocks.append(
                    DocumentBlock(
                        block_id=f"b{paragraph_index:05d}",
                        text=chunk,
                        paragraph_index=paragraph_index,
                        page_number=page_number,
                        section=current_section,
                        is_heading=is_heading,
                    )
                )
    return blocks


def _html_table_roles(rows: list[list[str]]) -> list[list[str]]:
    if not rows:
        return []
    width = max(len(row) for row in rows)
    normalized = [
        [cell.strip() for cell in row] + [""] * (width - len(row)) for row in rows
    ]
    header = normalized[0]
    target_columns = {
        index
        for index, cell in enumerate(header)
        if re.search(r"\b(?:targets?|goals?)\b|目标|承诺", cell, re.IGNORECASE)
    }
    progress_columns = {
        index
        for index, cell in enumerate(header)
        if re.search(r"\bprogress\b|\bstatus\b|进展", cell, re.IGNORECASE)
    }
    if target_columns and progress_columns:
        return [
            [
                "target"
                if index in target_columns
                else "progress"
                if index in progress_columns
                else "neutral"
                for index in range(width)
            ]
            for _ in normalized
        ]

    row_roles: list[str] = []
    for row in normalized:
        first = next((cell for cell in row if cell), "")
        if TABLE_TARGET_LABEL_RE.fullmatch(first):
            row_roles.append("target")
        elif TABLE_PROGRESS_LABEL_RE.fullmatch(first):
            row_roles.append("progress")
        else:
            row_roles.append("neutral")
    if {"target", "progress"}.issubset(row_roles):
        return [[role] * width for role in row_roles]
    return [["neutral"] * width for _ in normalized]


def _html_table_blocks(
    rows: list[list[str]],
    *,
    paragraph_start: int,
    section: str | None,
) -> list[DocumentBlock]:
    roles = _html_table_roles(rows)
    blocks: list[DocumentBlock] = []
    paragraph_index = paragraph_start
    first_row_is_header = bool(rows) and any(
        re.search(
            r"\b(?:targets?|goals?|progress|status)\b|目标|承诺|进展",
            cell,
            re.IGNORECASE,
        )
        for cell in rows[0]
    )
    for row_index, row in enumerate(rows):
        if row_index == 0 and first_row_is_header:
            continue
        cells = [cell.strip() for cell in row if cell.strip()]
        if not cells:
            continue
        role_row = roles[row_index] if row_index < len(roles) else []
        target_cells = [
            cell
            for index, cell in enumerate(row)
            if index < len(role_row) and role_row[index] == "target" and cell.strip()
        ]
        if target_cells:
            label = next(
                (
                    cell.strip()
                    for index, cell in enumerate(row)
                    if index < len(role_row)
                    and role_row[index] == "neutral"
                    and cell.strip()
                ),
                "",
            )
            text = " | ".join(
                [label, *target_cells] if label and label not in target_cells else target_cells
            )
            paragraph_index += 1
            blocks.append(
                DocumentBlock(
                    block_id=f"b{paragraph_index:05d}",
                    text=text,
                    paragraph_index=paragraph_index,
                    section=section,
                    source_type="table",
                    table_role="target",
                )
            )
            continue
        if role_row and all(role == "progress" for role in role_row if role):
            continue
        text = " | ".join(cells)
        if not text:
            continue
        paragraph_index += 1
        blocks.append(
            DocumentBlock(
                block_id=f"b{paragraph_index:05d}",
                text=text,
                paragraph_index=paragraph_index,
                section=section,
                source_type="table",
            )
        )
    return blocks


class _ReportHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[DocumentBlock] = []
        self.current_section: str | None = None
        self.paragraph_index = 0
        self.skip_depth = 0
        self.block_tag: str | None = None
        self.block_parts: list[str] = []
        self.div_nesting = 0
        self.hidden_font_depth = 0
        self.hidden_font_parts: list[str] = []
        self.current_page = "page-0"
        self.positioned_pages: dict[str, list[_HTMLPositionedText]] = {}
        self.active_position: tuple[float, float, float] | None = None
        self.table_depth = 0
        self.table_rows: list[list[str]] = []
        self.current_row: list[str] | None = None
        self.current_cell_parts: list[str] | None = None

    def _append_block(self, text: str, *, heading: bool = False) -> None:
        clean = _clean_html_text([text])
        if not clean:
            return
        self.paragraph_index += 1
        if heading:
            self.current_section = clean.lstrip("#").strip()
        self.blocks.append(
            DocumentBlock(
                block_id=f"b{self.paragraph_index:05d}",
                text=clean,
                paragraph_index=self.paragraph_index,
                section=self.current_section,
                is_heading=heading,
            )
        )

    def _flush_block(self) -> None:
        if self.block_tag is None:
            return
        if self.block_tag == "div" and self.active_position is not None:
            text = _clean_html_text(self.block_parts)
            if text:
                top, left, font_size = self.active_position
                self.positioned_pages.setdefault(self.current_page, []).append(
                    _HTMLPositionedText(
                        top=top,
                        left=left,
                        font_size=font_size,
                        text=text,
                    )
                )
            self.block_tag = None
            self.block_parts = []
            self.active_position = None
            self.div_nesting = 0
            return
        self._append_block(
            _clean_html_text(self.block_parts),
            heading=self.block_tag in HTML_HEADING_TAGS,
        )
        self.block_tag = None
        self.block_parts = []
        self.active_position = None
        self.div_nesting = 0

    def _flush_hidden_font(self) -> None:
        if self.hidden_font_depth:
            return
        self._append_block(_clean_html_text(self.hidden_font_parts))
        self.hidden_font_parts = []

    def _finish_table(self) -> None:
        if not self.table_rows:
            return
        table_blocks = _html_table_blocks(
            self.table_rows,
            paragraph_start=self.paragraph_index,
            section=self.current_section,
        )
        self.blocks.extend(table_blocks)
        self.paragraph_index += len(table_blocks)
        self.table_rows = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        tag = tag.casefold()
        attr_map = {name.casefold(): value or "" for name, value in attrs}
        if tag in HTML_SKIP_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag == "br" and (
            self.block_tag is not None or self.hidden_font_depth
        ):
            target = (
                self.current_cell_parts
                if self.current_cell_parts is not None
                else self.hidden_font_parts
                if self.hidden_font_depth
                else self.block_parts
            )
            target.append(" ")
            return
        if tag == "table":
            self._flush_block()
            self._flush_hidden_font()
            self.table_depth += 1
            return
        if self.table_depth:
            if tag == "tr":
                self.current_row = []
            elif tag in {"td", "th"}:
                self.current_cell_parts = []
            return
        if self.block_tag is not None:
            if tag == "div" and self.block_tag == "div":
                self.div_nesting += 1
            return
        if tag == "div":
            page_id = attr_map.get("id", "")
            if re.fullmatch(r"Page\d+", page_id, re.IGNORECASE):
                self.current_page = page_id
            if "position:absolute" in attr_map.get("style", "").casefold():
                self.block_tag = "div"
                self.block_parts = []
                self.div_nesting = 0
                style = attr_map.get("style", "")
                self.active_position = (
                    _css_px(style, "top", 0.0),
                    _css_px(style, "left", 0.0),
                    _css_px(style, "font-size", 12.0),
                )
            return
        if tag == "font":
            style = attr_map.get("style", "").casefold()
            if attr_map.get("size") == "1" or (
                "font-size:1pt" in style and "color:white" in style
            ):
                self._flush_block()
                self.hidden_font_depth += 1
                return
        if tag in HTML_HEADING_TAGS or tag in HTML_BLOCK_TAGS:
            self._flush_block()
            self.block_tag = tag
            self.block_parts = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.casefold()
        if tag in HTML_SKIP_TAGS:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth:
            return
        if self.table_depth:
            if tag in {"td", "th"} and self.current_cell_parts is not None:
                if self.current_row is not None:
                    self.current_row.append(
                        _clean_html_text(self.current_cell_parts)
                    )
                self.current_cell_parts = None
            elif tag == "tr" and self.current_row is not None:
                if any(self.current_row):
                    self.table_rows.append(self.current_row)
                self.current_row = None
            elif tag == "table":
                self._finish_table()
                self.table_depth = max(0, self.table_depth - 1)
            return
        if tag == "font" and self.hidden_font_depth:
            self.hidden_font_depth -= 1
            if self.hidden_font_depth == 0:
                self._flush_hidden_font()
            return
        if self.block_tag == "div":
            if tag == "div":
                if self.div_nesting:
                    self.div_nesting -= 1
                else:
                    self._flush_block()
            return
        if self.block_tag == tag:
            self._flush_block()

    def handle_data(self, data: str) -> None:
        if self.skip_depth or not data:
            return
        if self.current_cell_parts is not None:
            self.current_cell_parts.append(data)
        elif self.hidden_font_depth:
            self.hidden_font_parts.append(data)
        elif self.block_tag is not None:
            self.block_parts.append(data)

    def finish(self) -> None:
        self._flush_block()
        if self.hidden_font_parts:
            self._flush_hidden_font()
        positioned = _positioned_html_blocks(
            self.positioned_pages,
            paragraph_start=self.paragraph_index,
        )
        self.blocks.extend(positioned)
        self.paragraph_index += len(positioned)


def _ingest_pdf(data: bytes) -> tuple[list[DocumentBlock], list[str]]:
    reader = PdfReader(io.BytesIO(data))
    blocks: list[DocumentBlock] = []
    warnings: list[str] = []
    paragraph_index = 0
    current_section: str | None = None
    used_layout_blocks = False

    with pdfplumber.open(io.BytesIO(data)) as plumber_pdf:
        for page_number, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception as exc:  # noqa: BLE001 - isolate a malformed page.
                warnings.append(f"Page {page_number} could not be parsed: {exc}")
                continue
            pdf_page = None
            if _page_needs_layout(text):
                used_layout_blocks = True
                pdf_page = plumber_pdf.pages[page_number - 1]
                warnings.extend(_rotation_warnings(page_number, pdf_page))
                try:
                    layout_text = page.extract_text(extraction_mode="layout") or text
                except Exception:  # noqa: BLE001 - fall back to geometric layout.
                    layout_text = ""
                layout_regions = _pdf_text_regions(pdf_page)
                if not layout_regions or (
                    len(layout_regions) == 1 and len(layout_text) > 500
                ):
                    layout_regions = _layout_text_regions(layout_text)
                paragraphs = []
            else:
                layout_regions = []
                paragraphs = _split_plain_text(text)
                if text.strip() and not paragraphs:
                    paragraphs = [text.strip()]

            if _should_extract_pdf_tables(text):
                try:
                    pdf_page = pdf_page or plumber_pdf.pages[page_number - 1]
                    tables = pdf_page.find_tables()
                except Exception as exc:  # noqa: BLE001 - table extraction is best effort.
                    warnings.append(
                        f"Page {page_number} tables could not be parsed: {exc}"
                    )
                    tables = []
                for table in tables:
                    role_map = _table_role_map(pdf_page, table)
                    if not any(role == "target" for role in role_map.values()):
                        continue
                    seen_cells: set[str] = set()
                    for row_index, row in enumerate(table.rows):
                        for column_index, column in enumerate(table.columns):
                            table_role = role_map.get((row_index, column_index))
                            if table_role not in {"target", "progress"}:
                                continue
                            cell_bbox = (
                                column.bbox[0],
                                row.bbox[1],
                                column.bbox[2],
                                row.bbox[3],
                            )
                            try:
                                cell_text = " ".join(
                                    (
                                        pdf_page.crop(cell_bbox).extract_text() or ""
                                    ).split()
                                )
                            except Exception:  # noqa: BLE001, S112 - skip malformed cell.
                                continue
                            normalized_cell = re.sub(r"\s+", " ", cell_text).casefold()
                            if (
                                len(cell_text) < 8
                                or len(cell_text) > 1500
                                or normalized_cell in seen_cells
                            ):
                                continue
                            seen_cells.add(normalized_cell)
                            paragraph_index += 1
                            blocks.append(
                                DocumentBlock(
                                    block_id=f"b{paragraph_index:05d}",
                                    text=cell_text,
                                    paragraph_index=paragraph_index,
                                    page_number=page_number,
                                    section=current_section,
                                    is_heading=False,
                                    source_type="table",
                                    table_role=table_role,
                                )
                            )

            for region in layout_regions:
                paragraph_index += 1
                is_heading = _heading_like(region.text)
                if is_heading:
                    current_section = region.text.lstrip("#").strip()
                blocks.append(
                    DocumentBlock(
                        block_id=f"b{paragraph_index:05d}",
                        text=region.text,
                        paragraph_index=paragraph_index,
                        page_number=page_number,
                        section=current_section,
                        is_heading=is_heading,
                        source_type="paragraph",
                        table_role=(
                            None
                            if region.table_role == "neutral"
                            else region.table_role
                        ),
                    )
                )

            for paragraph in paragraphs:
                paragraph_index += 1
                is_heading = _heading_like(paragraph)
                if is_heading:
                    current_section = paragraph.lstrip("#").strip()
                blocks.append(
                    DocumentBlock(
                        block_id=f"b{paragraph_index:05d}",
                        text=paragraph,
                        paragraph_index=paragraph_index,
                        page_number=page_number,
                        section=current_section,
                        is_heading=is_heading,
                    )
                )

    if not blocks:
        raise ValueError("No text layer was found in the PDF. OCR is not included.")
    return (blocks if used_layout_blocks else _stitch_page_fragments(blocks)), warnings


def _rotation_warnings(page_number: int, page: object) -> list[str]:
    try:
        rotated = [
            char for char in getattr(page, "chars", ()) if not char.get("upright", True)
        ]
    except Exception:  # noqa: BLE001 - warning inspection is best effort.
        return []
    if not rotated:
        return []
    return [
        (
            f"Page {page_number}: rotated text discovered in "
            f"{len(rotated)} characters; extraction may be incomplete."
        )
    ]


def _page_needs_layout(text: str) -> bool:
    target_cue = re.search(
        r"\b(?:targets?|commitments?|commits?|pledges?|goals?|aims?\s+to|"
        r"plans?\s+to|will|by\s+(?:19|20)\d{2}|each\s+year|annually)\b|"
        r"(?:目标|承诺|计划|将在|将于|到\s*(?:19|20)\d{2}|每年|年度|定期)",
        text,
        re.IGNORECASE,
    )
    topic_cue = re.search(
        r"\b(?:climate|carbon|emission|energy|water|waste|recycl|supplier|"
        r"employee|workforce|board|diversity|privacy|safety|biodiversity)\b|"
        r"(?:气候|碳|排放|能源|水|废弃物|回收|供应商|员工|董事|女性|隐私|安全|"
        r"生物多样性)",
        text,
        re.IGNORECASE,
    )
    return bool(target_cue and topic_cue)


def _should_extract_pdf_tables(text: str) -> bool:
    signals = (
        text.count("%")
        + text.count("％")
        + len(re.findall(r"目标|target|goals?", text, re.IGNORECASE))
    )
    explicit_header = re.search(
        r"(?:管理目标|目标及承诺)[^\n]{0,100}(?:管理进展|进展)|"
        r"(?:goals?|targets?)[^\n]{0,100}progress",
        text,
        re.IGNORECASE,
    )
    return signals >= 3 and bool(explicit_header)


def _table_role_map(page, table) -> dict[tuple[int, int], str]:
    texts = _table_cell_texts(page, table)
    if not texts:
        return {}

    first_row = texts.get(0, {})
    goal_columns = {
        column
        for column, text in first_row.items()
        if "管理目标" in text or "目标及承诺" in text
    }
    progress_columns = {
        column
        for column, text in first_row.items()
        if "管理进展" in text or text.strip() == "进展"
    }
    if goal_columns and progress_columns:
        return {
            (row_index, column_index): (
                "target"
                if column_index in goal_columns
                else "progress"
                if column_index in progress_columns
                else "neutral"
            )
            for row_index, row in texts.items()
            for column_index in row
        }

    row_labels: dict[int, str] = {}
    for row_index, cells in texts.items():
        first_cell = cells[min(cells)].strip()
        if re.fullmatch(
            r"(?:目标|目标及承诺|阶段目标|关键目标|承诺|"
            r"goal|goals|target|targets)",
            first_cell,
            re.IGNORECASE,
        ):
            row_labels[row_index] = "target"
        elif re.fullmatch(
            r"(?:\d{4}\s*年?\s*)?(?:进展|progress|status)",
            first_cell,
            re.IGNORECASE,
        ):
            row_labels[row_index] = "progress"
    if {"target", "progress"}.issubset(row_labels.values()):
        ordered_labels = sorted(row_labels.items())
        result: dict[tuple[int, int], str] = {}
        active_role = "neutral"
        label_index = 0
        for row_index in sorted(texts):
            while (
                label_index < len(ordered_labels)
                and ordered_labels[label_index][0] <= row_index
            ):
                active_role = ordered_labels[label_index][1]
                label_index += 1
            for column_index in texts[row_index]:
                result[(row_index, column_index)] = active_role
        return result
    return {
        (row_index, column_index): "neutral"
        for row_index, row in texts.items()
        for column_index in row
    }


def _join_tokens(parts: list[str]) -> str:
    result = ""
    for part in parts:
        clean = part.strip()
        if not clean:
            continue
        if not result:
            result = clean
            continue
        separator = (
            ""
            if re.search(r"[\u3400-\u9fff]$", result)
            or re.match(r"^[\u3400-\u9fff]", clean)
            else " "
        )
        result = f"{result}{separator}{clean}"
    return result


def _layout_text_regions(text: str) -> list[_TextRegion]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    segments: list[_TextRegion] = []
    for line_index, line in enumerate(lines):
        start = 0
        for gap in re.finditer(r"\s{8,}", line):
            _append_layout_segment(segments, line, line_index, start, gap.start())
            start = gap.end()
        _append_layout_segment(segments, line, line_index, start, len(line))

    if not any(region.text for region in segments):
        return []

    _assign_layout_table_roles(segments)
    merged: list[_TextRegion] = []
    for segment in sorted(
        segments,
        key=lambda item: (item.top, item.x0, item.bottom),
    ):
        candidates = [
            region
            for region in merged[-120:]
            if 0 <= segment.top - region.bottom <= 1
            and _horizontal_overlap(region, segment) >= 0.30
            and not _layout_label_role(region.text)
            and not _layout_label_role(segment.text)
            and (
                segment.table_role == region.table_role
                or "neutral" in {segment.table_role, region.table_role}
            )
        ]
        if not candidates:
            merged.append(segment)
            continue
        target = min(
            candidates,
            key=lambda item: (
                abs(segment.top - item.bottom),
                abs(segment.x0 - item.x0),
            ),
        )
        target.x0 = min(target.x0, segment.x0)
        target.top = min(target.top, segment.top)
        target.x1 = max(target.x1, segment.x1)
        target.bottom = max(target.bottom, segment.bottom)
        target.text = _join_tokens([target.text, segment.text])

    page_height = max(1, len(lines))
    regions = [
        region
        for region in merged
        if region.text
        and not (region.top < 2 and len(region.text) > 100)
        and not (region.top > page_height * 0.94 and len(region.text) > 180)
    ]
    _assign_layout_table_roles(regions)
    return sorted(regions, key=lambda item: (round(item.top, 1), item.x0))


def _append_layout_segment(
    segments: list[_TextRegion],
    line: str,
    line_index: int,
    start: int,
    end: int,
) -> None:
    raw = line[start:end]
    clean = " ".join(raw.split())
    if not clean:
        return
    leading = len(raw) - len(raw.lstrip())
    trailing = len(raw) - len(raw.rstrip())
    segments.append(
        _TextRegion(
            x0=float(start + leading),
            top=float(line_index),
            x1=float(max(start + leading + 1, end - trailing)),
            bottom=float(line_index + 1),
            text=clean,
        )
    )


def _pdf_text_regions(page) -> list[_TextRegion]:
    try:
        words = page.extract_words(
            x_tolerance=2,
            y_tolerance=3,
            keep_blank_chars=False,
            use_text_flow=False,
        )
    except Exception:  # noqa: BLE001 - layout parsing is best effort.
        return []

    visual_lines: list[list[dict]] = []
    for word in sorted(words, key=lambda item: (float(item["top"]), float(item["x0"]))):
        target_line = None
        for line in reversed(visual_lines[-8:]):
            if abs(float(line[0]["top"]) - float(word["top"])) <= 3:
                target_line = line
                break
        if target_line is None:
            visual_lines.append([word])
        else:
            target_line.append(word)

    segments: list[_TextRegion] = []
    for line in visual_lines:
        current: list[dict] = []
        for word in sorted(line, key=lambda item: float(item["x0"])):
            if current and float(word["x0"]) - float(current[-1]["x1"]) > 12:
                segments.append(_segment_region(current))
                current = []
            current.append(word)
        if current:
            segments.append(_segment_region(current))

    _assign_layout_table_roles(segments)
    merged: list[_TextRegion] = []
    for segment in sorted(
        segments,
        key=lambda item: (item.top, item.x0, item.bottom),
    ):
        candidates = [
            region
            for region in merged[-120:]
            if 0 <= segment.top - region.bottom <= 12
            and _horizontal_overlap(region, segment) >= 0.30
            and not _layout_label_role(region.text)
            and not _layout_label_role(segment.text)
            and (
                segment.table_role == region.table_role
                or "neutral" in {segment.table_role, region.table_role}
            )
        ]
        if not candidates:
            merged.append(segment)
            continue
        target = min(
            candidates,
            key=lambda item: (
                abs(segment.top - item.bottom),
                abs(segment.x0 - item.x0),
            ),
        )
        target.x0 = min(target.x0, segment.x0)
        target.top = min(target.top, segment.top)
        target.x1 = max(target.x1, segment.x1)
        target.bottom = max(target.bottom, segment.bottom)
        target.text = _join_tokens([target.text, segment.text])

    page_height = float(getattr(page, "height", 0) or 0)
    regions = [
        region
        for region in merged
        if region.text
        and not (region.top < 50 and len(region.text) > 100)
        and not (page_height and region.top > page_height * 0.92)
    ]
    _assign_layout_table_roles(regions)
    return sorted(regions, key=lambda item: (round(item.top, 1), item.x0))


def _segment_region(words: list[dict]) -> _TextRegion:
    ordered = sorted(words, key=lambda item: float(item["x0"]))
    return _TextRegion(
        x0=min(float(item["x0"]) for item in ordered),
        top=min(float(item["top"]) for item in ordered),
        x1=max(float(item["x1"]) for item in ordered),
        bottom=max(float(item["bottom"]) for item in ordered),
        text=_join_tokens([str(item["text"]) for item in ordered]),
    )


def _horizontal_overlap(left: _TextRegion, right: _TextRegion) -> float:
    overlap = min(left.x1, right.x1) - max(left.x0, right.x0)
    if overlap <= 0:
        return 0.0
    smaller_width = max(1.0, min(left.x1 - left.x0, right.x1 - right.x0))
    return overlap / smaller_width


def _layout_label_role(text: str) -> str | None:
    normalized = text.strip().casefold()
    if re.fullmatch(
        r"(?:目标|目标及承诺|阶段目标|关键目标|承诺|"
        r"goal|goals|target|targets)",
        normalized,
    ):
        return "target"
    if re.fullmatch(
        r"(?:\d{4}\s*年?\s*)?(?:进展|progress|status)",
        normalized,
    ):
        return "progress"
    return None


def _assign_layout_table_roles(regions: list[_TextRegion]) -> None:
    labels = [
        (region.center_y, role)
        for region in regions
        if (role := _layout_label_role(region.text)) is not None
    ]
    target_headers = [
        region for region in regions if _layout_label_role(region.text) == "target"
    ]
    progress_headers = [
        region for region in regions if _layout_label_role(region.text) == "progress"
    ]
    header_pairs = [
        (target, progress)
        for target in target_headers
        for progress in progress_headers
        if abs(target.top - progress.top) <= 1.5
    ]
    if header_pairs:
        for region in regions:
            if _layout_label_role(region.text) is not None:
                continue
            preceding = [
                pair
                for pair in header_pairs
                if max(pair[0].top, pair[1].top) <= region.top
            ]
            if not preceding:
                continue
            target, progress = max(
                preceding,
                key=lambda pair: max(pair[0].top, pair[1].top),
            )
            if _horizontal_overlap(target, region) > 0:
                region.table_role = "target"
            elif _horizontal_overlap(progress, region) > 0:
                region.table_role = "progress"
            else:
                region.table_role = "neutral"
        return
    if {role for _, role in labels} != {"target", "progress"} or len(labels) < 2:
        return
    for region in regions:
        if _layout_label_role(region.text) is not None:
            continue
        nearest_center, nearest_role = min(
            labels,
            key=lambda item: abs(item[0] - region.center_y),
        )
        if abs(nearest_center - region.center_y) <= 60:
            region.table_role = nearest_role


def _table_cell_texts(page, table) -> dict[int, dict[int, str]]:
    result: dict[int, dict[int, str]] = {}
    for row_index, row in enumerate(table.rows):
        for column_index, column in enumerate(table.columns):
            bbox = (
                column.bbox[0],
                row.bbox[1],
                column.bbox[2],
                row.bbox[3],
            )
            try:
                text = " ".join((page.crop(bbox).extract_text() or "").split())
            except Exception:  # noqa: BLE001, S112 - skip malformed cell.
                continue
            if text:
                result.setdefault(row_index, {})[column_index] = text
    return result


def _stitch_page_fragments(blocks: list[DocumentBlock]) -> list[DocumentBlock]:
    """Join a paragraph that continues across a PDF page boundary."""
    stitched: list[DocumentBlock] = []
    for block in blocks:
        previous_index = next(
            (
                index
                for index in range(len(stitched) - 1, -1, -1)
                if not stitched[index].is_heading
            ),
            None,
        )
        previous = stitched[previous_index] if previous_index is not None else None
        if (
            previous is not None
            and not block.is_heading
            and previous.source_type == "paragraph"
            and block.source_type == "paragraph"
            and previous.page_number is not None
            and block.page_number == previous.page_number + 1
            and not re.search(r"[。！？!?；;：:.]\s*$", previous.text)
        ):
            separator = "" if re.search(r"[\u4e00-\u9fff]$", previous.text) else " "
            previous.text = f"{previous.text}{separator}{block.text}".strip()
            continue
        stitched.append(block)
    return stitched


def _validate_docx_archive(data: bytes) -> None:
    try:
        with ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_DOCX_ENTRIES:
                raise ValueError(
                    f"DOCX archive exceeds the {MAX_DOCX_ENTRIES}-entry limit."
                )

            total_uncompressed = 0
            seen: set[str] = set()
            for entry in entries:
                normalized = entry.filename.replace("\\", "/")
                member = PurePosixPath(normalized)
                if (
                    member.is_absolute()
                    or not member.parts
                    or ".." in member.parts
                    or any(part in {"", "."} for part in member.parts)
                    or any(":" in part for part in member.parts)
                ):
                    raise ValueError(
                        f"DOCX archive contains an unsafe path: {entry.filename}"
                    )
                if entry.is_dir():
                    continue

                key = normalized.casefold()
                if key in seen:
                    raise ValueError(
                        f"DOCX archive contains a duplicate entry: {entry.filename}"
                    )
                seen.add(key)
                if entry.flag_bits & 0x1:
                    raise ValueError("Encrypted DOCX entries are not supported.")
                file_type = (entry.external_attr >> 16) & 0o170000
                if file_type == 0o120000:
                    raise ValueError("Symbolic links are not allowed in DOCX files.")
                if entry.file_size > MAX_DOCX_ENTRY_BYTES:
                    raise ValueError(
                        "DOCX archive contains an entry above the 100 MB limit."
                    )
                if (
                    entry.file_size > 1024 * 1024
                    and entry.compress_size > 0
                    and entry.file_size
                    > entry.compress_size * MAX_DOCX_COMPRESSION_RATIO
                ):
                    raise ValueError(
                        "DOCX archive contains an unsafe compression ratio."
                    )
                total_uncompressed += entry.file_size
                if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise ValueError(
                        "DOCX archive exceeds the 256 MB uncompressed limit."
                    )
    except BadZipFile as exc:
        raise ValueError("The DOCX file could not be parsed.") from exc


def _ingest_docx(data: bytes) -> tuple[list[DocumentBlock], list[str]]:
    _validate_docx_archive(data)
    document = Document(io.BytesIO(data))
    blocks: list[DocumentBlock] = []
    warnings: list[str] = []
    paragraph_index = 0
    current_section: str | None = None

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        paragraph_index += 1
        style_name = paragraph.style.name if paragraph.style else ""
        is_heading = style_name.lower().startswith(
            ("heading", "标题")
        ) or _heading_like(text)
        if is_heading:
            current_section = text.lstrip("#").strip()
        blocks.append(
            DocumentBlock(
                block_id=f"b{paragraph_index:05d}",
                text=text,
                paragraph_index=paragraph_index,
                section=current_section,
                is_heading=is_heading,
            )
        )

    for table_index, table in enumerate(document.tables, start=1):
        rows = [
            [cell.text.strip() for cell in row.cells]
            for row in table.rows
            if any(cell.text.strip() for cell in row.cells)
        ]
        table_blocks = _html_table_blocks(
            rows,
            paragraph_start=paragraph_index,
            section=current_section or f"Table {table_index}",
        )
        blocks.extend(table_blocks)
        paragraph_index += len(table_blocks)

    if not blocks:
        raise ValueError(
            "The DOCX file contains no readable paragraphs or table cells."
        )
    return blocks, warnings


def _ingest_text(data: bytes) -> tuple[list[DocumentBlock], list[str]]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("gb18030")
    paragraphs = _split_plain_text(text)
    blocks: list[DocumentBlock] = []
    paragraph_index = 0
    current_section: str | None = None
    for paragraph_index, paragraph in enumerate(paragraphs, start=1):
        is_heading = _heading_like(paragraph)
        if is_heading:
            current_section = paragraph.lstrip("#").strip()
        blocks.append(
            DocumentBlock(
                block_id=f"b{paragraph_index:05d}",
                text=paragraph,
                paragraph_index=paragraph_index,
                section=current_section,
                is_heading=is_heading,
            )
        )
    if not blocks:
        raise ValueError("The text file is empty.")
    return blocks, []


def _ingest_html(data: bytes) -> tuple[list[DocumentBlock], list[str]]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("gb18030")
    parser = _ReportHTMLParser()
    parser.feed(text)
    parser.close()
    parser.finish()
    if not parser.blocks:
        raise ValueError("The HTML file contains no readable paragraphs or tables.")
    return parser.blocks, []


def ingest_bytes(data: bytes, filename: str) -> IngestedDocument:
    if not data:
        raise ValueError("The uploaded file is empty.")
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(
            f"Unsupported file type '{extension or '(none)'}'. Supported: {supported}"
        )

    try:
        if extension == ".pdf":
            blocks, warnings = _ingest_pdf(data)
        elif extension == ".docx":
            blocks, warnings = _ingest_docx(data)
        elif extension in {".html", ".htm"}:
            blocks, warnings = _ingest_html(data)
        else:
            blocks, warnings = _ingest_text(data)
    except ValueError:
        raise
    except (
        BadZipFile,
        KeyError,
        PDFSyntaxError,
        PackageNotFoundError,
        PdfReadError,
        XMLSyntaxError,
    ) as exc:
        label = extension.lstrip(".").upper()
        raise ValueError(f"The {label} file could not be parsed.") from exc

    return IngestedDocument(
        filename=filename,
        extension=extension,
        sha256=hashlib.sha256(data).hexdigest(),
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
        warnings=warnings,
    )


def ingest_path(path: str | Path) -> IngestedDocument:
    file_path = Path(path)
    return ingest_bytes(file_path.read_bytes(), file_path.name)
