const form = document.querySelector("#monitor-form");
const previousFile = document.querySelector("#previous-file");
const currentFile = document.querySelector("#current-file");
const previousName = document.querySelector("#previous-name");
const currentName = document.querySelector("#current-name");
const statusLine = document.querySelector("#status-line");
const errorPanel = document.querySelector("#error-panel");
const results = document.querySelector("#results");
const summary = document.querySelector("#summary");
const changes = document.querySelector("#changes");
const evidenceRequests = document.querySelector("#evidence-requests");
const disclaimer = document.querySelector("#disclaimer");
let lastPayload = null;

function node(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text !== undefined && text !== null) item.textContent = String(text);
  return item;
}

function render(report) {
  summary.replaceChildren();
  changes.replaceChildren();
  evidenceRequests.replaceChildren();
  disclaimer.textContent = report.disclaimer;
  const cards = [
    [report.summary.statement_change_count, "Statement changes"],
    [report.summary.high_materiality_count, "High materiality"],
    [report.summary.affected_control_count, "Affected controls"],
    [report.summary.added_count, "Added"],
    [report.summary.removed_count, "Removed"],
  ];
  for (const [value, label] of cards) {
    const card = node("article", "summary-card");
    card.append(node("strong", "", value), node("span", "", label));
    summary.append(card);
  }
  const heading = node("h2", "", "Changes");
  changes.append(heading);
  for (const item of report.changes) {
    const card = node("article", "revisability-check");
    card.append(node("h3", "", `${item.change_type} · ${item.materiality}`));
    card.append(node("p", "", (item.categories || []).join(", ") || "No mapped category"));
    card.append(node("p", "", `Affected controls: ${(item.affected_controls || []).join(", ") || "none"}`));
    const text = item.current?.excerpt || item.previous?.excerpt || "";
    card.append(node("blockquote", "", text));
    changes.append(card);
  }
  const requestHeading = node("h2", "", "Evidence requests");
  evidenceRequests.append(requestHeading);
  const list = node("ul");
  for (const item of report.evidence_requests || []) list.append(node("li", "", item));
  evidenceRequests.append(list);
  results.hidden = false;
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

previousFile.addEventListener("change", () => {
  previousName.textContent = previousFile.files[0]?.name || "No file selected";
});
currentFile.addEventListener("change", () => {
  currentName.textContent = currentFile.files[0]?.name || "No file selected";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!previousFile.files[0] || !currentFile.files[0]) {
    errorPanel.textContent = "Choose both snapshots.";
    errorPanel.hidden = false;
    return;
  }
  const data = new FormData();
  data.append("previous_file", previousFile.files[0]);
  data.append("current_file", currentFile.files[0]);
  data.append("source_id", document.querySelector("#source-id").value);
  data.append("source_label", document.querySelector("#source-label").value);
  data.append("profile", document.querySelector("#profile").value);
  data.append("scope", document.querySelector("#scope").value);
  statusLine.textContent = "Comparing snapshots…";
  errorPanel.hidden = true;
  try {
    const response = await fetch("/api/monitor", { method: "POST", body: data });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
    lastPayload = payload;
    render(payload.report);
    statusLine.textContent = "Comparison complete.";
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
      `ai-change-monitor.${kind === "markdown" ? "md" : kind}`,
      kind === "html" ? "text/html" : kind === "markdown" ? "text/markdown" : "application/json",
    );
  });
});
