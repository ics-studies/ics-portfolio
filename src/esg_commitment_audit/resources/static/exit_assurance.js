const form = document.querySelector("#exit-form");
const fileInput = document.querySelector("#exit-file");
const fileName = document.querySelector("#exit-name");
const statusLine = document.querySelector("#status-line");
const errorPanel = document.querySelector("#error-panel");
const results = document.querySelector("#results");
const summary = document.querySelector("#summary");
const controls = document.querySelector("#controls");
const evidenceRequests = document.querySelector("#evidence-requests");
const disclaimer = document.querySelector("#disclaimer");
let lastPayload = null;

function node(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text !== undefined && text !== null) item.textContent = String(text);
  return item;
}

fileInput.addEventListener("change", () => {
  fileName.textContent = fileInput.files[0]?.name || "No file selected";
});

function render(report) {
  summary.replaceChildren();
  controls.replaceChildren();
  evidenceRequests.replaceChildren();
  disclaimer.textContent = report.disclaimer;
  const cards = [
    [report.summary.control_count, "Controls"],
    [report.summary.operationally_evidenced_count, "Operational"],
    [report.summary.independently_verified_count, "Independent"],
    [report.summary.written_only_high_priority_count, "High-priority gaps"],
    [report.summary.absent_count, "Absent"],
  ];
  for (const [value, label] of cards) {
    const card = node("article", "summary-card");
    card.append(node("strong", "", value), node("span", "", label));
    summary.append(card);
  }
  const heading = node("h2", "", `Exit controls · ${report.scope_label}`);
  controls.append(heading);
  for (const item of report.controls) {
    const card = node("article", "revisability-check");
    const top = node("div", "check-heading");
    top.append(node("h3", "", item.label), node("span", "grade-pill", item.grade));
    card.append(top, node("p", "", item.rationale));
    if (item.written_evidence?.length) card.append(node("blockquote", "", item.written_evidence[0].excerpt));
    if (item.supporting_artifacts?.length) card.append(node("p", "", `Artifacts: ${item.supporting_artifacts.join(", ")}`));
    if (item.requires_human_confirmation) card.append(node("p", "notice", "Human confirmation required."));
    controls.append(card);
  }
  evidenceRequests.append(node("h2", "", "Evidence requests"));
  const list = node("ul");
  for (const item of report.evidence_requests || []) list.append(node("li", "", item));
  evidenceRequests.append(list);
  results.hidden = false;
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!fileInput.files[0]) return;
  const data = new FormData();
  data.append("file", fileInput.files[0]);
  statusLine.textContent = "Assessing exit evidence…";
  errorPanel.hidden = true;
  try {
    const response = await fetch("/api/exit-assurance", { method: "POST", body: data });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
    lastPayload = payload;
    render(payload.report);
    statusLine.textContent = "Assessment complete.";
  } catch (error) {
    errorPanel.textContent = error.message;
    errorPanel.hidden = false;
    statusLine.textContent = "";
  }
});

function download(content, filename, type) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([content], { type }));
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

document.querySelectorAll("[data-download]").forEach((button) => {
  button.addEventListener("click", () => {
    if (!lastPayload) return;
    const kind = button.dataset.download;
    download(
      kind === "json" ? JSON.stringify(lastPayload.report, null, 2) : lastPayload[kind],
      `ai-exit-assurance.${kind === "markdown" ? "md" : kind}`,
      kind === "html" ? "text/html" : kind === "markdown" ? "text/markdown" : "application/json",
    );
  });
});
