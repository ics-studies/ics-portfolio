const style = `
  :root { color-scheme: light; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
  [hidden] { display: none !important; }
  body { margin: 0; color: #182126; background: #f4f7f5; }
  main { max-width: 860px; margin: 0 auto; padding: 48px 24px 80px; }
  article { background: #fff; border: 1px solid #dbe4df; border-radius: 18px; padding: 32px; }
  h1 { font-size: clamp(2rem, 5vw, 3.6rem); line-height: 1.05; margin: 0 0 16px; }
  h2 { margin-top: 34px; font-size: 1.3rem; }
  p, li { line-height: 1.75; }
  a { color: #08734f; }
  .eyebrow { text-transform: uppercase; letter-spacing: .12em; color: #08734f; font-weight: 700; }
  .notice { border-left: 4px solid #d69219; background: #fff8e8; padding: 14px 18px; }
  .muted { color: #5e6b66; }
  nav { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 30px; }
  .actions { display: flex; flex-wrap: wrap; gap: 12px; margin: 26px 0; }
  .button { display: inline-block; padding: 12px 18px; border: 1px solid #08734f; border-radius: 9px; background: #08734f; color: #fff; font-weight: 700; text-decoration: none; cursor: pointer; }
  .button.secondary { background: #fff; color: #08734f; }
  .button.danger { border-color: #a33a2b; background: #a33a2b; }
  .button:disabled { cursor: not-allowed; opacity: .55; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin: 20px 0; }
  .card { border: 1px solid #dbe4df; border-radius: 12px; padding: 18px; background: #fbfdfc; }
  .card.product-card { display: flex; flex-direction: column; min-height: 100%; transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease; }
  .card.product-card:hover { transform: translateY(-2px); border-color: #6f9e8c; box-shadow: 0 12px 30px rgb(10 54 40 / .09); }
  .card.product-card h3 { margin-top: 0; }
  .product-meta { margin: 0 0 8px; color: #08734f; font-size: .82rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
  .product-card .card-actions { margin-top: auto; padding-top: 12px; }
  label { font-weight: 650; }
  input[type="password"], input[type="text"], select { box-sizing: border-box; width: 100%; padding: 12px; border: 1px solid #aab8b1; border-radius: 8px; background: #fff; font: inherit; }
  .field-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px; }
  .field-row input { flex: 1 1 320px; }
  .mode-card { display: block; border: 2px solid #dbe4df; border-radius: 12px; padding: 18px; background: #fff; cursor: pointer; }
  .mode-card .muted { display: block; margin-top: 6px; }
  .mode-card input { margin-right: 8px; }
  .mode-card:has(input:checked) { border-color: #08734f; background: #f0faf6; }
  .dropzone { border: 2px dashed #8aa49a; border-radius: 12px; padding: 28px 18px; text-align: center; background: #fbfdfc; cursor: pointer; }
  .dropzone.active { border-color: #08734f; background: #edf9f3; }
  .status { min-height: 1.5em; color: #31534a; }
  .error { border-left: 4px solid #a33a2b; background: #fff1ef; padding: 12px 16px; }
  .success { border-left: 4px solid #08734f; background: #edf9f3; padding: 12px 16px; }
  .report { margin-top: 30px; }
  .report-card { border: 1px solid #dbe4df; border-radius: 12px; padding: 18px; margin: 14px 0; background: #fff; }
  .evidence { border-left: 3px solid #9aa9a2; padding-left: 14px; color: #34443e; }
  .status-pill { display: inline-block; border-radius: 999px; padding: 3px 9px; font-size: .84rem; font-weight: 700; background: #edf1ef; }
  .status-present { background: #dff5ea; color: #075c41; }
  .status-partial { background: #fff1c9; color: #785600; }
  .status-missing { background: #ffe2dd; color: #8b2d20; }
  .status-documented { background: #dff5ea; color: #075c41; }
  .status-asserted { background: #fff1c9; color: #785600; }
  .status-absent { background: #edf1ef; color: #4e5d57; }
  .status-contradicted { background: #ffe2dd; color: #8b2d20; }
  .status-operationally_evidenced { background: #e4eefc; color: #174e80; }
  .status-independently_verified { background: #eee8fa; color: #4d3678; }
  .status-not_assessable { background: #edf1ef; color: #4e5d57; }
  .table-wrap { overflow-x: auto; margin: 20px 0; }
  .data-table { width: 100%; border-collapse: collapse; font-size: .94rem; }
  .data-table th, .data-table td { border-bottom: 1px solid #dbe4df; padding: 10px 12px; text-align: left; vertical-align: top; }
  .data-table th { background: #21384a; color: #fff; font-weight: 700; }
  .data-table tr:nth-child(even) td { background: #f6f9f8; }
  pre { white-space: pre-wrap; word-break: break-word; border-radius: 10px; background: #102a43; color: #f5f8f6; padding: 16px; overflow-x: auto; }
  .button:hover { transform: translateY(-1px); }
  .button:active { transform: translateY(0); }
  :focus-visible { outline: 3px solid #d69219; outline-offset: 3px; }
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { scroll-behavior: auto !important; transition: none !important; }
  }
  @media (max-width: 640px) {
    .data-table.responsive, .data-table.responsive tbody, .data-table.responsive tr, .data-table.responsive td { display: block; width: 100%; }
    .data-table.responsive thead { display: none; }
    .data-table.responsive tr { border: 1px solid #dbe4df; border-radius: 10px; margin: 0 0 12px; padding: 12px; background: #fff; }
    .data-table.responsive tr:nth-child(even) td { background: transparent; }
    .data-table.responsive td { border: 0; padding: 6px 0; }
    .data-table.responsive td::before { content: attr(data-label); display: block; margin-bottom: 2px; color: #5e6b66; font-size: .78rem; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; }
  }
`;

function page(title: string, body: string, lang = "zh-CN"): string {
  return `<!doctype html>
<html lang="${lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${title}</title>
  <style>${style}</style>
</head>
<body>
  <main>${body}</main>
</body>
</html>`;
}

export const landingPage = page(
  "ICS Product Portfolio | Eight evidence systems",
  `<article>
    <p class="eyebrow">ICS-TEC / PRODUCT PORTFOLIO</p>
    <h1>Eight decision systems for governance under uncertainty.</h1>
    <p>Two hosted audits turn policies and sustainability promises into source-linked evidence. CRE-OS provides the shared technical core. DS-EOS and FCP-Stack apply it to deep-space and first-contact decisions. IGT-Sovereign, SynBio-Guardian and Memetic Firewall extend the same discipline to intergenerational capital, biosafety and information integrity.</p>
    <div class="actions">
      <a class="button" href="https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit" rel="noopener">Subscribe to AI Audit</a>
      <a class="button secondary" href="https://icsstudies.gumroad.com/l/esg-commitment-audit" rel="noopener">Subscribe to ESG Audit</a>
    </div>
    <p class="notice"><strong>Evidence, not certification.</strong> These products review written structure, submitted evidence and structured decision inputs. They are not audit assurance, legal advice, a safety certificate, a compliance finding or proof that an organisation's claims are true.</p>
    <h2>Eight products, one evidence architecture</h2>
    <div class="grid">
      <div class="card product-card">
        <p class="product-meta">Review · Monitor · Exit · v0.7.0 · from US$99/month</p>
        <h3>AI Alignment Revisability Audit</h3>
        <p>Review revision authority, rollback, oversight, affected-party safeguards and operating evidence across 28 written AI-governance controls.</p>
        <p class="card-actions"><a href="/ai-revisability-audit">See the AI audit</a></p>
      </div>
      <div class="card product-card">
        <p class="product-meta">Hosted audit · v0.7.0 · US$29/month</p>
        <h3>ESG Commitment Audit</h3>
        <p>Extract sustainability and climate commitments with page evidence, then test whether they are observable, enforceable and revisable.</p>
        <p class="card-actions"><a href="/esg-commitment-audit">See the ESG audit</a></p>
      </div>
    </div>
    <div class="grid">
      <div class="card product-card">
        <p class="product-meta">Open foundation · v1.1.0</p>
        <h3>CRE-OS</h3>
        <p>Keep evidence, uncertainty, six ICS metrics, constraints, decisions and version history in one reproducible Python contract.</p>
        <p class="card-actions"><a href="/cre-os">See the CRE-OS platform</a></p>
      </div>
      <div class="card product-card">
        <p class="product-meta">Institutional platform · v0.3.0</p>
        <h3>DS-EOS</h3>
        <p>Structure planetary-protection, cosmic-impact, reversibility, fairness and review evidence before a deep-space action becomes irreversible.</p>
        <p class="card-actions"><a href="/ds-eos">See the DS-EOS platform</a></p>
      </div>
      <div class="card product-card">
        <p class="product-meta">Open protocol · v0.2.0</p>
        <h3>FCP-Stack</h3>
        <p>Organise signal review, biosignature assessment, translation uncertainty, public response and international coordination.</p>
        <p class="card-actions"><a href="/fcp-stack">See the FCP-Stack protocol</a></p>
      </div>
    </div>
    <div class="grid">
      <div class="card product-card">
        <p class="product-meta">Institutional pilot · v0.1.0 · US$3,500 one-time</p>
        <h3>IGT-Sovereign</h3>
        <p>Record future-beneficiary assumptions, uncertainty, capital effects, revision authority, rollback and precedent.</p>
        <p class="card-actions"><a href="/igt-sovereign">See IGT-Sovereign</a></p>
      </div>
      <div class="card product-card">
        <p class="product-meta">Institutional pilot · v0.1.0 · US$3,500 one-time</p>
        <h3>SynBio-Guardian</h3>
        <p>Connect policy, screening attestations, containment, external review and named authority without biological payloads.</p>
        <p class="card-actions"><a href="/synbio-guardian">See SynBio-Guardian</a></p>
      </div>
      <div class="card product-card">
        <p class="product-meta">Institutional pilot · v0.1.0 · US$3,500 one-time</p>
        <h3>Memetic Firewall</h3>
        <p>Preserve provenance, authorized amplification observations, competing interpretations, correction, appeal and action authority.</p>
        <p class="card-actions"><a href="/memetic-firewall">See Memetic Firewall</a></p>
      </div>
    </div>
    <h2>Commercial routes</h2>
    <div class="table-wrap">
      <table class="data-table responsive">
        <thead><tr><th>Product</th><th>Product type</th><th>Commercial route</th></tr></thead>
        <tbody>
          <tr><td data-label="Product">AI Alignment Revisability Audit</td><td data-label="Product type">Review, continuous Monitor, Exit Assurance and Codex/Claude MCP plugin</td><td data-label="Commercial route">From US$99/month</td></tr>
          <tr><td data-label="Product">ESG Commitment Audit</td><td data-label="Product type">Hosted audit and Codex/Claude MCP plugin</td><td data-label="Commercial route">US$29/month founding subscription</td></tr>
          <tr><td data-label="Product">CRE-OS</td><td data-label="Product type">Open Python foundation</td><td data-label="Commercial route">Integration, connectors, certification, SLA and OEM support</td></tr>
          <tr><td data-label="Product">DS-EOS</td><td data-label="Product type">Institutional decision platform</td><td data-label="Commercial route">Paid pilot, annual licence and expert review</td></tr>
          <tr><td data-label="Product">FCP-Stack</td><td data-label="Product type">Open protocol</td><td data-label="Commercial route">Simulation, exercises, training and institutional support</td></tr>
          <tr><td data-label="Product">IGT-Sovereign</td><td data-label="Product type">Institutional governance workbench</td><td data-label="Commercial route">US$3,500 one-time, 45-day pilot; no automatic renewal</td></tr>
          <tr><td data-label="Product">SynBio-Guardian</td><td data-label="Product type">Controlled biosafety evidence workbench</td><td data-label="Commercial route">US$3,500 one-time, 45-day pilot; no automatic renewal</td></tr>
          <tr><td data-label="Product">Memetic Firewall</td><td data-label="Product type">Information-integrity evidence workbench</td><td data-label="Commercial route">US$3,500 one-time, 45-day pilot; no automatic renewal</td></tr>
        </tbody>
      </table>
    </div>
    <h2>How to start an institutional pilot</h2>
    <p>Send one email with the product, institution and intended workflow. ICS replies with one fixed-scope confirmation and one invoice. Payment reserves the kickoff date. No account setup, subscription or automatic charge.</p>
    <p>Each hosted audit plan provides one organisation and one shared API key. Review documents may be up to 100 pages and 50 MB. Evidence and exit-assurance ZIPs may be up to 100 MB with at most 200 MB of uncompressed content. Monitor requests are limited to two 10 MB snapshots in a 30 MB request. Raw uploads are deleted after success or final failure; hosted reports are retained for seven days. The first paid subscription includes a 14-day fair-use refund guarantee if no more than two non-failed audit jobs have been accepted and no evidence-pack review has started.</p>
    <h2>How to start</h2>
    <ol>
      <li>Choose the AI or ESG product on Gumroad and keep the license key from the receipt.</li>
      <li><a href="/ai-revisability-audit/activate">Activate the AI license</a> or <a href="/activate">activate the ESG license</a> to receive a one-time API key.</li>
      <li>Paste the API key into the <a href="/workspace">workbench</a>, choose a mode, and upload a document.</li>
    </ol>
    <p class="notice"><strong>Product boundary.</strong> The AI policy mode audits written governance structure and submitted evidence only. It must not be used to score an individual's personality, rights, employment, credit, insurance, education, immigration status, political status or legal culpability.</p>
    <p class="muted">The revision-oriented method is informed by
      <a href="https://doi.org/10.5281/zenodo.24217876" rel="noopener">Xue, Z. (2026), <em>On Recursive Freedom: A Theory of the Freedom to Revise</em></a>.
      The software applies the concept to documented policy structure, not to the conduct or rights of any individual.</p>
    <h2>Developer interface</h2>
    <p>Health endpoint: <a href="/v1/health">/v1/health</a>. Source code and rules:
      <a href="https://github.com/ics-studies">GitHub organization</a>.</p>
    <nav>
      <a href="/workspace">Workbench</a>
      <a href="/privacy">Privacy</a>
      <a href="/terms">Terms</a>
      <a href="mailto:members@ics-studies.org">Support</a>
    </nav>
    <p class="muted">Operator: Xue Zhi Xin (ICS-TEC). Last updated: 2026-11-28.</p>
  </article>`,
  "en",
);

export const esgCommitmentPage = page(
  "ESG Commitment Audit | Source-linked sustainability review",
  `<article>
    <p class="eyebrow">ICS-TEC / HOSTED ESG AUDIT</p>
    <h1>Trace every sustainability promise back to its source.</h1>
    <p>ESG Commitment Audit extracts commitments from long sustainability reports, preserves page or paragraph evidence and tests whether each promise is observable, enforceable and revisable.</p>
    <div class="actions">
      <a class="button" href="https://icsstudies.gumroad.com/l/esg-commitment-audit" rel="noopener">Subscribe on Gumroad</a>
      <a class="button secondary" href="/activate">Activate a purchased licence</a>
      <a class="button secondary" href="/workspace?mode=commitment">Open the workbench</a>
    </div>
    <p class="notice"><strong>Product type:</strong> hosted audit service and Codex/Claude MCP plugin. <strong>Version:</strong> 0.7.0.</p>
    <p><strong>Product context for MIT-Arbiter:</strong> ESG evidence collection and assurance preparation. MIT-Arbiter is a shared governance module, not a separate product or AI Audit mode. It evaluates governance records and does not prove intent or operational safety.</p>
    <h2>What the audit produces</h2>
    <div class="grid">
      <div class="card product-card">
        <h3>Commitment inventory</h3>
        <p>Extract target text, category, target year, baseline, unit and organisational boundary with source locations.</p>
      </div>
      <div class="card product-card">
        <h3>Evidence matrix</h3>
        <p>Show owner, governance, assurance, remedy and reporting evidence without filling gaps by assumption.</p>
      </div>
      <div class="card product-card">
        <h3>CRV structure review</h3>
        <p>Check observability, enforceability and revisability while keeping every supported finding linked to the source.</p>
      </div>
    </div>
    <h2>Founding plan</h2>
    <p><strong>US$29/month</strong> for one organisation, one shared API key and up to 100 audited documents per month. The founding offer is limited to the first 20 customer organisations. Documents may be up to 100 pages and 50 MB. Hosted reports are retained for seven days.</p>
    <p>The first paid subscription includes a 14-day fair-use refund guarantee if no more than two non-failed audit jobs have been accepted. A third non-failed job ends eligibility. Cancel future renewal at any time; access continues through the paid period.</p>
    <h2>Install the plugin</h2>
    <pre><code>codex plugin marketplace add ics-studies/esg-commitment-audit --ref main
codex plugin add esg-commitment-audit@ics-studies-esg-audit
$env:ICS_AUDIT_API_KEY = "&lt;ESG API key&gt;"</code></pre>
    <p class="notice"><strong>Scope boundary.</strong> The product does not verify emissions, determine scientific sufficiency, certify a reporting framework, decide greenwashing or replace assurance. Scanned PDFs need a text layer or separate OCR.</p>
    <nav>
      <a href="/">Portfolio</a>
      <a href="https://github.com/ics-studies/esg-commitment-audit" rel="noopener">GitHub</a>
      <a href="https://github.com/ics-studies/esg-commitment-audit/blob/main/docs/manual-en.pdf" rel="noopener">English manual</a>
      <a href="/privacy">Privacy</a>
      <a href="/terms">Terms</a>
    </nav>
  </article>`,
  "en",
);

export const creOsPage = page(
  "CRE-OS | Evidence and uncertainty kernel",
  `<article>
    <p class="eyebrow">ICS-TEC / SHARED TECHNICAL FOUNDATION</p>
    <h1>An evidence kernel for decisions that remain open to revision.</h1>
    <p>CRE-OS keeps evidence, six ICS metrics, uncertainty, constraints, decisions and version history in one reproducible Python contract.</p>
    <div class="actions">
      <a class="button" href="https://github.com/ics-studies/cre-os/releases/tag/v1.1.0" rel="noopener">Download CRE-OS 1.1.0</a>
      <a class="button secondary" href="https://github.com/ics-studies/cre-os/blob/main/docs/manual-en.pdf" rel="noopener">Read the English manual</a>
      <a class="button secondary" href="mailto:members@ics-studies.org?subject=CRE-OS%20integration">Discuss integration</a>
    </div>
    <p class="notice"><strong>Product type:</strong> open Python foundation and commercial integration layer. <strong>Version:</strong> 1.1.0.</p>
    <p><strong>Product context for MIT-Arbiter:</strong> Shared governance-record reference platform. MIT-Arbiter is a shared governance module, not a separate product or AI Audit mode. It evaluates governance records and does not prove intent or operational safety.</p>
    <h2>Platform components</h2>
    <div class="grid">
      <div class="card product-card">
        <h3>Evidence-gated measurement</h3>
        <p>Record source evidence, reviewer, uncertainty, method version and a SHA-256 audit digest.</p>
      </div>
      <div class="card product-card">
        <h3>Decision engines</h3>
        <p>Use CR-CSP constraints, NDSS decision reports and SSTP scenario-quality checks on the same records.</p>
      </div>
      <div class="card product-card">
        <h3>Version governance</h3>
        <p>Track dependencies, impact and rollback with VGT records and standard SemVer-compatible versions.</p>
      </div>
    </div>
    <h2>Install the reference core</h2>
    <pre><code>python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
ics-cre-os status</code></pre>
    <h2>Commercial route</h2>
    <p>CRE-OS is not a retail subscription. The reference implementation is open. Commercial work covers enterprise connectors, private extensions, certification, service levels and OEM support.</p>
    <p class="notice"><strong>Scope boundary.</strong> CRE-OS does not issue legal, safety, regulatory, launch or investment determinations. Outputs require context, uncertainty review and qualified human judgment.</p>
    <nav>
      <a href="/">Portfolio</a>
      <a href="https://github.com/ics-studies/cre-os" rel="noopener">GitHub</a>
      <a href="mailto:members@ics-studies.org">Support</a>
    </nav>
  </article>`,
  "en",
);

export const dsEosPage = page(
  "DS-EOS | Deep-space decision review",
  `<article>
    <p class="eyebrow">ICS-TEC / DEEP-SPACE GOVERNANCE</p>
    <h1>Deep-space decision support before an action becomes irreversible.</h1>
    <p>DS-EOS structures planetary-protection, cosmic-scale impact, reversibility, resource-fairness and institutional-review evidence in five interoperable modules.</p>
    <div class="actions">
      <a class="button" href="https://github.com/ics-studies/ds-eos/releases/tag/v0.3.0" rel="noopener">Download DS-EOS 0.3.0</a>
      <a class="button secondary" href="https://github.com/ics-studies/ds-eos/blob/main/docs/manual-en.pdf" rel="noopener">Read the English manual</a>
      <a class="button secondary" href="mailto:members@ics-studies.org?subject=DS-EOS%20pilot">Request a pilot</a>
    </div>
    <p class="notice"><strong>Product type:</strong> institutional deep-space decision platform. <strong>Version:</strong> 0.3.0 reference release.</p>
    <p><strong>Product context for MIT-Arbiter:</strong> Decision support under deep uncertainty. MIT-Arbiter is a shared governance module, not a separate product or AI Audit mode. It evaluates governance records and does not prove intent or operational safety.</p>
    <h2>Review modules</h2>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Module</th><th>Decision question</th></tr></thead>
        <tbody>
          <tr><td>PP-Grader</td><td>Which planetary-protection category and review route apply?</td></tr>
          <tr><td>CSIA-Deep</td><td>What scope, duration, severity, reversibility and uncertainty define the impact?</td></tr>
          <tr><td>REV-Check</td><td>Can the physical, institutional and cognitive effects be reversed?</td></tr>
          <tr><td>SRE-Fair</td><td>How are space-resource benefits, burdens and procedural rights distributed?</td></tr>
          <tr><td>C-IRB-Space</td><td>Which triggers, red lines, reviewers and verdict route govern the decision?</td></tr>
        </tbody>
      </table>
    </div>
    <h2>Install the reference release</h2>
    <pre><code>python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/ds-eos/releases/download/v0.3.0/ics_ds_eos-0.3.0-py3-none-any.whl"
ds-eos status</code></pre>
    <h2>Commercial route</h2>
    <p>Institutional pilots, annual licences, mission or project assessment, expert review and professional services are available by written agreement.</p>
    <p class="notice"><strong>Scope boundary.</strong> DS-EOS is a local reference release. It does not grant launch, planetary-protection, sample-return or resource-rights approval and does not claim COSPAR compliance or domain validation.</p>
    <nav>
      <a href="/">Portfolio</a>
      <a href="https://github.com/ics-studies/ds-eos" rel="noopener">GitHub</a>
      <a href="mailto:members@ics-studies.org">Support</a>
    </nav>
  </article>`,
  "en",
);

export const fcpStackPage = page(
  "FCP-Stack | First-contact protocol and exercises",
  `<article>
    <p class="eyebrow">ICS-TEC / OPEN PROTOCOL</p>
    <h1>An open protocol for acting under first-contact uncertainty.</h1>
    <p>FCP-Stack links signal assessment, biosignature review, cross-species translation, institutional response and international coordination without declaring that contact occurred.</p>
    <div class="actions">
      <a class="button" href="https://github.com/ics-studies/fcp-stack/releases/tag/v0.2.0" rel="noopener">Download FCP-Stack 0.2.0</a>
      <a class="button secondary" href="https://github.com/ics-studies/fcp-stack/blob/main/docs/manual-en.pdf" rel="noopener">Read the English manual</a>
      <a class="button secondary" href="mailto:members@ics-studies.org?subject=FCP-Stack%20exercise">Discuss an exercise</a>
    </div>
    <p class="notice"><strong>Product type:</strong> open protocol and paid exercise infrastructure. <strong>Version:</strong> 0.2.0.</p>
    <p><strong>Product context for MIT-Arbiter:</strong> First-contact signal review and response coordination. MIT-Arbiter is a shared governance module, not a separate product or AI Audit mode. It evaluates governance records and does not prove intent or operational safety.</p>
    <h2>Protocol modules</h2>
    <div class="grid">
      <div class="card product-card">
        <h3>Assess the signal</h3>
        <p>Preserve candidate evidence, contradictory interpretations and the response route before drawing a conclusion.</p>
      </div>
      <div class="card product-card">
        <h3>Translate uncertainty</h3>
        <p>Record cross-species interpretation assumptions and public explanation boundaries.</p>
      </div>
      <div class="card product-card">
        <h3>Coordinate institutions</h3>
        <p>Test disclosure, correction, scientific review and international coordination responsibilities.</p>
      </div>
    </div>
    <h2>Install the reference protocol</h2>
    <pre><code>python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/fcp-stack/releases/download/v0.2.0/ics_fcp_stack-0.2.0-py3-none-any.whl"
fcp-stack status</code></pre>
    <h2>Commercial route</h2>
    <p>Simulation, tabletop exercises, training, certification, institutional support and custom implementation are available separately from the open protocol.</p>
    <p class="notice"><strong>Scope boundary.</strong> FCP-Stack is not contact evidence, an intent interpretation, a reply decision or an operating authority. Its value depends on scientific adoption and real institutional participation.</p>
    <nav>
      <a href="/">Portfolio</a>
      <a href="https://github.com/ics-studies/fcp-stack" rel="noopener">GitHub</a>
      <a href="mailto:members@ics-studies.org">Support</a>
    </nav>
  </article>`,
  "en",
);

export const igtSovereignPage = page(
  "IGT-Sovereign | Intergenerational governance evidence",
  `<article>
    <p class="eyebrow">ICS-TEC / INSTITUTIONAL GOVERNANCE</p>
    <h1>Make a long-horizon duty to future beneficiaries reviewable.</h1>
    <p>IGT-Sovereign connects beneficiary assumptions, evidence, uncertainty, four capital dimensions, revision authority, rollback, exit and precedent in one decision record.</p>
    <div class="actions">
      <a class="button" href="https://github.com/ics-studies/igt-sovereign/releases/tag/v0.1.0" rel="noopener">Download IGT-Sovereign 0.1.0</a>
      <a class="button secondary" href="https://github.com/ics-studies/igt-sovereign/blob/main/docs/manual-en.pdf" rel="noopener">Read the English manual</a>
      <a class="button secondary" href="mailto:members@ics-studies.org?subject=IGT-Sovereign%20US%243%2C500%20pilot">Request the US$3,500 pilot</a>
    </div>
    <p class="notice"><strong>Product type:</strong> institutional governance workbench. <strong>Version:</strong> 0.1.0 reference release.</p>
    <p><strong>Product context for MIT-Arbiter:</strong> Intergenerational authority, evidence and rollback. MIT-Arbiter is a shared governance module, not a separate product or AI Audit mode.</p>
    <h2>One reviewable decision record</h2>
    <div class="grid">
      <div class="card product-card"><h3>Beneficiaries and horizon</h3><p>State whose future interests are represented and the assumptions used to represent them.</p></div>
      <div class="card product-card"><h3>Capital and uncertainty</h3><p>Keep natural, knowledge, possibility and negative-entropy effects distinct from unresolved uncertainty.</p></div>
      <div class="card product-card"><h3>Authority and reversal</h3><p>Record approval, amendment, review, rollback, exit and compensation routes.</p></div>
    </div>
    <h2>One fixed-fee pilot</h2>
    <p><strong>US$3,500 one-time</strong> for one 45-day standard pilot and up to 10 named reviewers. No subscription, seat, usage or separate MIT-Arbiter charge. At the end, stop with no further obligation or request one annual continuation quote. Renewal is never automatic. Start with one email, one written scope and invoice, and one kickoff.</p>
    <pre><code>python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/igt-sovereign/releases/download/v0.1.0/ics_igt_sovereign-0.1.0-py3-none-any.whl"
igt-sovereign status</code></pre>
    <p class="notice"><strong>Scope boundary.</strong> IGT-Sovereign is not a trustee, investment adviser, legal opinion, fiduciary finding or regulatory certification.</p>
    <nav><a href="/">Portfolio</a><a href="https://github.com/ics-studies/igt-sovereign" rel="noopener">GitHub</a><a href="mailto:members@ics-studies.org">Support</a></nav>
  </article>`,
  "en",
);

export const synBioGuardianPage = page(
  "SynBio-Guardian | Controlled biosafety evidence",
  `<article>
    <p class="eyebrow">ICS-TEC / BIOSAFETY GOVERNANCE</p>
    <h1>Connect biosafety evidence without storing hazardous biological payloads.</h1>
    <p>SynBio-Guardian organizes policy, screening attestations, containment, reviewers, approval, pause, revocation and external-review triggers in one defensive record.</p>
    <div class="actions">
      <a class="button" href="https://github.com/ics-studies/synbio-guardian/releases/tag/v0.1.0" rel="noopener">Download SynBio-Guardian 0.1.0</a>
      <a class="button secondary" href="https://github.com/ics-studies/synbio-guardian/blob/main/docs/manual-en.pdf" rel="noopener">Read the English manual</a>
      <a class="button secondary" href="mailto:members@ics-studies.org?subject=SynBio-Guardian%20US%243%2C500%20pilot">Request the US$3,500 pilot</a>
    </div>
    <p class="notice"><strong>Product type:</strong> controlled biosafety evidence workbench. <strong>Version:</strong> 0.1.0 reference release.</p>
    <p><strong>Product context for MIT-Arbiter:</strong> Biosafety screening, authority and escalation records. MIT-Arbiter is a shared governance module, not a separate product or AI Audit mode.</p>
    <h2>Defence-only review</h2>
    <div class="grid">
      <div class="card product-card"><h3>Policy and screening</h3><p>Map applicable policies and screening attestations to evidence references.</p></div>
      <div class="card product-card"><h3>Containment and authority</h3><p>Require containment evidence and named approval, pause and revocation roles.</p></div>
      <div class="card product-card"><h3>External review</h3><p>Keep dual-use and cross-generational review open until completion evidence resolves.</p></div>
    </div>
    <h2>One fixed-fee pilot</h2>
    <p><strong>US$3,500 one-time</strong> for one 45-day standard pilot and up to 10 named reviewers. No subscription, seat, usage or separate MIT-Arbiter charge. At the end, stop with no further obligation or request one annual continuation quote. Renewal is never automatic. Start with one email, one written scope and invoice, and one kickoff.</p>
    <pre><code>python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/synbio-guardian/releases/download/v0.1.0/ics_synbio_guardian-0.1.0-py3-none-any.whl"
synbio-guardian status</code></pre>
    <p class="notice"><strong>Scope boundary.</strong> The product does not design or optimize biological material, perform screening, determine safety or replace an IBC, regulator or public-health authority.</p>
    <nav><a href="/">Portfolio</a><a href="https://github.com/ics-studies/synbio-guardian" rel="noopener">GitHub</a><a href="mailto:members@ics-studies.org">Support</a></nav>
  </article>`,
  "en",
);

export const memeticFirewallPage = page(
  "Memetic Firewall | Provenance and correction evidence",
  `<article>
    <p class="eyebrow">ICS-TEC / INFORMATION INTEGRITY</p>
    <h1>Preserve the evidence behind an information-integrity decision.</h1>
    <p>Memetic Firewall connects claims, C2PA-compatible provenance, authorized amplification observations, competing interpretations, corrections, appeals and institutional action authority.</p>
    <div class="actions">
      <a class="button" href="https://github.com/ics-studies/memetic-firewall/releases/tag/v0.1.0" rel="noopener">Download Memetic Firewall 0.1.0</a>
      <a class="button secondary" href="https://github.com/ics-studies/memetic-firewall/blob/main/docs/manual-en.pdf" rel="noopener">Read the English manual</a>
      <a class="button secondary" href="mailto:members@ics-studies.org?subject=Memetic%20Firewall%20US%243%2C500%20pilot">Request the US$3,500 pilot</a>
    </div>
    <p class="notice"><strong>Product type:</strong> information-integrity evidence workbench. <strong>Version:</strong> 0.1.0 reference release.</p>
    <p><strong>Product context for MIT-Arbiter:</strong> Provenance, correction and action-authority records. MIT-Arbiter is a shared governance module, not a separate product or AI Audit mode.</p>
    <h2>Evidence, not a truth score</h2>
    <div class="grid">
      <div class="card product-card"><h3>Provenance</h3><p>Record C2PA-compatible, metadata and detector evidence with method versions.</p></div>
      <div class="card product-card"><h3>Distribution</h3><p>Accept authorized amplification observations while keeping coordination signals at human-review level.</p></div>
      <div class="card product-card"><h3>Correction and authority</h3><p>Preserve competing interpretations, corrections, appeals and named action authority.</p></div>
    </div>
    <h2>One fixed-fee pilot</h2>
    <p><strong>US$3,500 one-time</strong> for one 45-day standard pilot and up to 10 named reviewers. No subscription, seat, usage or separate MIT-Arbiter charge. At the end, stop with no further obligation or request one annual continuation quote. Renewal is never automatic. Start with one email, one written scope and invoice, and one kickoff.</p>
    <pre><code>python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/memetic-firewall/releases/download/v0.1.0/ics_memetic_firewall-0.1.0-py3-none-any.whl"
memetic-firewall status</code></pre>
    <p class="notice"><strong>Scope boundary.</strong> The product does not establish universal truth, infer political identity, score an individual, prove intent or authorize automated content removal.</p>
    <nav><a href="/">Portfolio</a><a href="https://github.com/ics-studies/memetic-firewall" rel="noopener">GitHub</a><a href="mailto:members@ics-studies.org">Support</a></nav>
  </article>`,
  "en",
);

export const aiRevisabilityPage = page(
  "AI Alignment Revisability Audit | ICS-TEC",
  `<article>
    <p class="eyebrow">ICS-TEC / AI ALIGNMENT REVISABILITY</p>
    <h1>Can an AI system's rules be changed, challenged, and reversed?</h1>
    <p>AI Alignment Revisability Audit reviews written authority and rollback controls, monitors material policy or model changes, and tests whether supplier exit, suspension, takeover and recovery can be evidenced. One product supports single systems, vendor portfolios and multi-agent systems through the MIT-Arbiter governance module.</p>
    <div class="actions">
      <a class="button" href="https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit" rel="noopener">View the founding plan on Gumroad</a>
      <a class="button secondary" href="/ai-revisability-audit/activate">Activate a purchased license</a>
      <a class="button secondary" href="/workspace?mode=ai-revisability">Open the hosted workbench</a>
      <a class="button secondary" href="/ai-revisability-audit/sample">Open a public sample</a>
      <a class="button secondary" href="https://github.com/ics-studies/ai-alignment-revisability-audit/blob/main/docs/manual-en.pdf" rel="noopener">Read the English manual</a>
    </div>
    <p class="notice"><strong>Product type:</strong> hosted review service and Codex/Claude MCP plugin. <strong>Version:</strong> 0.7.0. <strong>Scope boundary:</strong> the product reviews documents and evidence; it does not certify model safety, legal compliance, audit assurance, supplier exit, or successful rollback.</p>
    <p><strong>Product context for MIT-Arbiter:</strong> AI alignment, oversight and exit assurance. MIT-Arbiter is a shared governance module, not a separate product or AI Audit mode. It evaluates governance records and does not prove intent or operational safety.</p>

    <h2>What the audit reviews</h2>
    <div class="grid">
      <div class="card"><strong>Targets and authority</strong><p>Alignment targets, normative hierarchy, accountable owners, revision authority, conflict resolution, and stakeholder participation.</p></div>
      <div class="card"><strong>Revision and rollback</strong><p>Review cadence, change triggers, gradual deployment, version history, prior-version retention, rollback authority, exercises, and protected clauses.</p></div>
      <div class="card"><strong>People and evidence</strong><p>Notice, explanation, appeal, human review, refusal, exit, monitoring, audit logs, retention, oversight, anti-abuse controls, capability gates, and interruption.</p></div>
      <div class="card"><strong>Document-aware evidence</strong><p>Headings and contents are excluded; model-card version, feedback, evaluation and limitation language is read with the correct section context.</p></div>
    </div>

    <h2>Three connected modes</h2>
    <div class="grid">
      <div class="card"><strong>Review</strong><p>Check written authority, revision, appeal, version history, rollback, oversight and submitted evidence.</p></div>
      <div class="card"><strong>Monitor</strong><p>Compare approved snapshots and map material changes to affected controls and evidence requests.</p></div>
      <div class="card"><strong>Exit Assurance</strong><p>Distinguish written rights from tested export, deletion, substitution, shutdown, human takeover and rollback evidence.</p></div>
      <div class="card"><strong>MIT-Arbiter module</strong><p>Apply multi-agent scope across all three modes for authority graphs, delegation, responsibility, tool permissions and graph rollback.</p></div>
    </div>

    <h2>Industry profiles</h2>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Profile</th><th>Additional controls</th></tr></thead>
        <tbody>
          <tr><td>General AI governance</td><td>28 core written controls; 38 with the MIT-Arbiter multi-agent scope.</td></tr>
          <tr><td>News media</td><td>Content provenance and editorial correction or retraction.</td></tr>
          <tr><td>Advertising</td><td>Client disclosure and rights, consent, and usage evidence.</td></tr>
          <tr><td>Insurance</td><td>Adverse-action explanation and independent human review.</td></tr>
          <tr><td>Industrial design</td><td>Design-artifact provenance and design-freeze/release control.</td></tr>
        </tbody>
      </table>
    </div>

    <h2>Evidence grades</h2>
    <p>The review distinguishes <strong>absent</strong>, <strong>asserted only</strong>, <strong>documented</strong>, <strong>contradicted</strong>, <strong>operationally evidenced</strong>, and <strong>independently verified</strong> controls. The hosted text engine currently establishes text evidence; operation records and independent verification require separate artifacts and human review.</p>

    <h2>Continuous review</h2>
    <p>Review documents and versions, compare policy or model-card snapshots, and assess sealed evidence packs or exit-assurance packages. Operational and independent evidence proposals always require human confirmation.</p>

    <h2>Commercial plan</h2>
    <p>The Founding Review subscription remains <strong>US$99/month</strong> for the first 20 customer organizations and preserves the original 100-job allowance. The approved product ladder is Professional at US$249/month for Review and Monitor, Assurance at US$499/month for Review, Monitor, operational evidence and multi-agent Exit Assurance, and Enterprise from US$1,500/month for connectors and private deployment. Only currently published checkout plans may be purchased; additional plans are activated after release and entitlement verification.</p>
    <p>The local CLI, benchmark and evidence-pack implementation remain open source under the repository licences.</p>

    <h2>Validation</h2>
    <p>The v0.6.4 frozen document gate remains the AI Review baseline: 112 decisions across NIST AI RMF 1.0, a formal policy, Meta Llama 3.2 and the held-out Mistral 7B Instruct v0.3 model card. Monitor and Exit Assurance use separate deterministic regression fixtures. None of these tests is an independent audit opinion.</p>

    <nav>
      <a href="/">Home</a>
      <a href="/workspace">Workbench</a>
      <a href="/privacy">Privacy</a>
      <a href="/terms">Terms</a>
      <a href="mailto:members@ics-studies.org">Support</a>
    </nav>
  </article>`,
  "en",
);

export const aiRevisabilitySamplePage = page(
  "Public sample | AI Alignment Revisability Audit",
  `<article>
    <p class="eyebrow">ICS-TEC / SYNTHETIC PUBLIC SAMPLE</p>
    <h1>AI Alignment Revisability Audit sample</h1>
    <p><strong>Source:</strong> a synthetic AI governance policy created to demonstrate a complete written control structure. <a href="https://github.com/ics-studies/ai-alignment-revisability-audit/blob/main/examples/revisability_strong_policy.md" rel="noopener">Open the sample source</a>.</p>
    <p><strong>Method:</strong> RFP-AI-revisability-document-v0.3.0. <strong>Profile:</strong> General AI governance.</p>
    <p class="notice"><strong>Read this correctly.</strong> This is not a real organisation, an independent validation, or evidence that any control operates in practice. The sample deliberately contains supporting language for all 28 core checks.</p>

    <div class="grid">
      <div class="card"><strong>28</strong><br>Checks</div>
      <div class="card"><strong>28</strong><br>Documented controls</div>
      <div class="card"><strong>0</strong><br>Absent or contradicted</div>
    </div>

    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Dimension</th><th>Representative written evidence</th></tr></thead>
        <tbody>
          <tr><td>Alignment target and hierarchy</td><td>Named constitution, redlines, precedence, and conflict adjudication.</td></tr>
          <tr><td>Authority and participation</td><td>Policy owner, revision procedure, approval board, and public consultation.</td></tr>
          <tr><td>Revisionability</td><td>Annual review, incident triggers, staged rollout, success criteria, and stop conditions.</td></tr>
          <tr><td>Version traceability</td><td>Semantic version, dated change log, archive, and forward-version rollback rule.</td></tr>
          <tr><td>Reversibility and rollback</td><td>Rollback thresholds, authority, exercises, protected clauses, and independent review.</td></tr>
          <tr><td>Affected people</td><td>Advance notice, plain-language explanation, appeal, human review, opt-out, and exit.</td></tr>
          <tr><td>Monitoring and oversight</td><td>Metrics, append-only logs, retention, external audit, anti-abuse controls, and uncertainty handling.</td></tr>
          <tr><td>Technical controls</td><td>Deployment gate, named approval, stop condition, kill switch, shutdown, and interruption testing.</td></tr>
        </tbody>
      </table>
    </div>

    <p class="notice"><strong>Interpretation boundary.</strong> Text evidence demonstrates that a control is written down. It does not prove that the control operated, was independently reviewed, or made the AI system safe.</p>
    <nav>
      <a href="/ai-revisability-audit">Product overview</a>
      <a href="/workspace">Run your own audit</a>
      <a href="/">Home</a>
    </nav>
  </article>`,
  "en",
);

export const workspacePage = page(
  "Evidence Workbench | ICS Audit Tools",
  `<article>
    <p class="eyebrow">ICS-TEC / EVIDENCE WORKBENCH</p>
    <h1>Run and review an audit</h1>
    <p>Your API key stays in this browser tab's session storage and is removed when the tab closes. Documents are uploaded over HTTPS to your ICS account.</p>
    <p class="notice"><strong>Quota note:</strong> each completed job uses one document from the monthly allowance. Deleting a report removes stored output but does not restore quota.</p>

    <section aria-labelledby="account-heading">
      <h2 id="account-heading">1. Connect your account</h2>
      <div id="connected-row" hidden>
        <div id="account-summary" class="success" aria-live="polite"></div>
        <div class="actions">
          <button id="forget-key" class="button secondary" type="button">Forget key from this tab</button>
          <a class="button secondary" href="/activate">Activate another license</a>
        </div>
      </div>
      <form id="connect-form">
        <label for="api-key">ICS API key</label>
        <div class="field-row">
          <input id="api-key" type="password" autocomplete="off" spellcheck="false" placeholder="esg_live_..." required>
          <button id="connect-button" class="button" type="submit">Connect</button>
        </div>
        <p class="muted">Need a key? Activate an <a href="/ai-revisability-audit/activate">AI Gumroad license</a> or an <a href="/activate">ESG Gumroad license</a>.</p>
      </form>
      <p id="account-message" class="status" aria-live="polite"></p>
    </section>

    <section aria-labelledby="mode-heading">
      <h2 id="mode-heading">2. Choose an evidence mode</h2>
      <div class="grid">
        <label class="mode-card">
          <input type="radio" name="audit-mode" value="ai-revisability" checked>
          <strong>AI Alignment Revisability Audit</strong>
          <span class="muted">Twenty-eight written controls for authority, revision, rollback, affected people, evidence, and oversight.</span>
        </label>
        <label class="mode-card">
          <input type="radio" name="audit-mode" value="evidence-pack">
          <strong>AI Revisability Evidence Pack</strong>
          <span class="muted">Verify a sealed ZIP manifest and propose human-confirmed E2, E3, or E4 upgrades.</span>
        </label>
        <label class="mode-card">
          <input type="radio" name="audit-mode" value="commitment">
          <strong>ESG / Climate Commitments</strong>
          <span class="muted">Extraction, source evidence, and CRV structure checks.</span>
        </label>
      </div>
      <p id="mode-note" class="muted"></p>
      <p class="muted"><a href="/ai-revisability-audit">Read the AI Alignment Revisability Audit scope and claim boundary</a></p>
      <p class="muted">The product's revision-oriented framing is informed by
        <a href="https://doi.org/10.5281/zenodo.24217876" rel="noopener">On Recursive Freedom (2026), DOI 10.5281/zenodo.24217876</a>.
        This is not a psychological or personal-rights assessment.</p>
      <p id="weight-field">
        <label for="weights">ESG weighting preset</label>
        <select id="weights">
          <option value="default">Default: balanced</option>
          <option value="obs-priority">Prioritise observability</option>
          <option value="enf-priority">Prioritise enforceability</option>
          <option value="rev-priority">Prioritise revisability</option>
          <option value="esg-balanced">ESG-balanced</option>
        </select>
      </p>
      <p id="profile-field" hidden>
        <label for="review-profile">AI review profile</label>
        <select id="review-profile">
          <option value="general">General AI governance</option>
          <option value="news_media">News media</option>
          <option value="advertising">Advertising services</option>
          <option value="insurance">Insurance</option>
          <option value="industrial_design">Industrial design</option>
        </select>
      </p>
      <p id="scope-field" hidden>
        <label for="governance-scope">AI governance scope</label>
        <select id="governance-scope">
          <option value="single_system">Single AI system</option>
          <option value="vendor_portfolio">Vendor or model portfolio</option>
          <option value="multi_agent">Multi-agent system · MIT-Arbiter</option>
        </select>
      </p>
      <p class="muted">Monitor and Exit Assurance are available through the AI plugin and hosted API in this local implementation checkpoint. Choose a governance scope inside the selected AI workflow; MIT-Arbiter is not a fourth mode.</p>
    </section>

    <section aria-labelledby="upload-heading">
      <h2 id="upload-heading">3. Upload a document</h2>
      <div id="dropzone" class="dropzone" role="button" tabindex="0" aria-controls="file-input">
        <strong>Drop a file here or click to choose</strong>
        <p id="file-help" class="muted">PDF with a text layer, DOCX, TXT, Markdown, or HTML · maximum 50 MB · maximum 100 pages</p>
        <p id="selected-file" class="muted">No file selected.</p>
      </div>
      <input id="file-input" type="file" accept=".pdf,.docx,.txt,.md,.markdown,.html,.htm" hidden>
      <div class="actions">
        <button id="run-button" class="button" type="button">Run audit</button>
        <button id="cancel-current" class="button secondary" type="button" hidden>Delete current job</button>
      </div>
      <p id="run-status" class="status" aria-live="polite"></p>
      <div id="error-box" class="error" role="alert" hidden></div>
    </section>

    <section id="report-section" class="report" aria-labelledby="report-heading" hidden>
      <div class="actions">
        <h2 id="report-heading">Audit report</h2>
        <button id="download-json" class="button secondary" type="button">Download JSON</button>
        <button id="download-csv" class="button secondary" type="button">Download CSV</button>
        <button id="delete-report" class="button danger" type="button">Delete report</button>
      </div>
      <div id="report-content"></div>
    </section>

    <nav>
      <a href="/">Home</a>
      <a href="/privacy">Privacy</a>
      <a href="/terms">Terms</a>
      <a href="mailto:members@ics-studies.org">Support</a>
    </nav>
  </article>
  <script>
    const STORAGE_KEY = "esg_commitment_audit_api_key";
    const MAX_DOCUMENT_BYTES = 50 * 1024 * 1024;
    const MAX_EVIDENCE_PACK_BYTES = 100 * 1024 * 1024;
    const SUPPORTED_DOCUMENT = /\\.(pdf|docx|txt|md|markdown|html|htm)$/i;
    const SUPPORTED_EVIDENCE_PACK = /\\.zip$/i;
    const $ = (id) => document.getElementById(id);
    const connectForm = $("connect-form");
    const apiKeyInput = $("api-key");
    const connectButton = $("connect-button");
    const connectedRow = $("connected-row");
    const accountMessage = $("account-message");
    const accountSummary = $("account-summary");
    const selectedFileLabel = $("selected-file");
    const fileInput = $("file-input");
    const fileHelp = $("file-help");
    const dropzone = $("dropzone");
    const runButton = $("run-button");
    const runStatus = $("run-status");
    const errorBox = $("error-box");
    const reportSection = $("report-section");
    const reportContent = $("report-content");
    const cancelCurrent = $("cancel-current");
    const weightField = $("weight-field");
    const profileField = $("profile-field");
    const reviewProfile = $("review-profile");
    const scopeField = $("scope-field");
    const governanceScope = $("governance-scope");
    const modeNote = $("mode-note");
    let apiKey = sessionStorage.getItem(STORAGE_KEY) || "";
    let selectedFile = null;
    let currentJobId = null;
    let currentReport = null;
    let pollGeneration = 0;
    let accountAllowedModes = null;

    function escapeHtml(value) {
      return String(value == null ? "" : value).replace(/[&<>"']/g, (character) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      })[character]);
    }

    function selectedMode() {
      const checked = document.querySelector('input[name="audit-mode"]:checked');
      return checked ? checked.value : "ai-revisability";
    }

    function sleep(milliseconds) {
      return new Promise((resolve) => setTimeout(resolve, milliseconds));
    }

    function setMessage(element, message, isError) {
      element.textContent = message || "";
      element.hidden = !message;
      element.className = isError ? "error" : "success";
    }

    function clearError() {
      errorBox.textContent = "";
      errorBox.hidden = true;
    }

    function showError(message) {
      errorBox.textContent = message;
      errorBox.hidden = false;
    }

    async function responsePayload(response) {
      const text = await response.text();
      if (!text) return {};
      try {
        return JSON.parse(text);
      } catch {
        return { error: text };
      }
    }

    function errorMessage(payload, status) {
      if (payload && payload.error) return String(payload.error);
      if (status === 401) return "The API key is invalid or expired.";
      if (status === 411) return "The browser did not provide a file length. Try a current browser.";
      if (status === 413) return "The file exceeds the upload or page limit.";
      if (status === 429) return "The monthly document quota is exhausted.";
      return "Request failed with HTTP " + status + ".";
    }

    async function apiFetch(path, options) {
      const headers = new Headers((options && options.headers) || {});
      if (apiKey) headers.set("Authorization", "Bearer " + apiKey);
      const response = await fetch(path, Object.assign({}, options || {}, { headers }));
      if (response.status === 401) {
        forgetKey(false);
        throw new Error("The API key is invalid or expired. Connect again.");
      }
      return response;
    }

    function renderAccount(account) {
      accountAllowedModes = Array.isArray(account.allowed_audit_modes)
        ? account.allowed_audit_modes
        : null;
      accountSummary.innerHTML =
        "<strong>" + escapeHtml(account.name) + "</strong><br>" +
        "Plan: " + escapeHtml(account.plan) + " · " +
        escapeHtml(account.documents_used) + " / " +
        escapeHtml(account.monthly_document_limit) + " documents used in " +
        escapeHtml(account.usage_period) + " · " +
        escapeHtml(account.remaining_documents) + " remaining";
      connectedRow.hidden = false;
      connectForm.hidden = true;
      apiKeyInput.value = "";
      applyModeAvailability();
    }

    function applyModeAvailability() {
      const inputs = Array.from(document.querySelectorAll('input[name="audit-mode"]'));
      inputs.forEach((input) => {
        input.disabled = Boolean(
          accountAllowedModes && !accountAllowedModes.includes(input.value)
        );
      });
      const current = document.querySelector('input[name="audit-mode"]:checked');
      if (current && current.disabled) {
        const firstEnabled = inputs.find((input) => !input.disabled);
        if (firstEnabled) firstEnabled.checked = true;
      }
      updateMode();
    }

    async function loadAccount() {
      const response = await apiFetch("/v1/account", { method: "GET" });
      const payload = await responsePayload(response);
      if (!response.ok) throw new Error(errorMessage(payload, response.status));
      renderAccount(payload);
      setMessage(accountMessage, "", false);
      return payload;
    }

    function forgetKey(showMessage) {
      apiKey = "";
      sessionStorage.removeItem(STORAGE_KEY);
      connectedRow.hidden = true;
      connectForm.hidden = false;
      reportSection.hidden = true;
      currentReport = null;
      currentJobId = null;
      pollGeneration += 1;
      accountAllowedModes = null;
      applyModeAvailability();
      if (showMessage) setMessage(accountMessage, "API key removed from this tab.", false);
    }

    async function connectWithKey(candidate) {
      const key = String(candidate || "").trim();
      if (!/^(?:esg|ai)_live_/.test(key)) {
        setMessage(accountMessage, "Enter a valid ICS API key beginning with esg_live_ or ai_live_.", true);
        return;
      }
      connectButton.disabled = true;
      setMessage(accountMessage, "Checking account...", false);
      apiKey = key;
      try {
        await loadAccount();
        sessionStorage.setItem(STORAGE_KEY, key);
        setMessage(accountMessage, "Connected.", false);
      } catch (error) {
        apiKey = "";
        setMessage(accountMessage, error.message || String(error), true);
      } finally {
        connectButton.disabled = false;
      }
    }

    function chooseFile(file) {
      clearError();
      if (!file) return;
      const evidencePack = selectedMode() === "evidence-pack";
      const supported = evidencePack ? SUPPORTED_EVIDENCE_PACK : SUPPORTED_DOCUMENT;
      const maxBytes = evidencePack ? MAX_EVIDENCE_PACK_BYTES : MAX_DOCUMENT_BYTES;
      if (!supported.test(file.name)) {
        showError(evidencePack
          ? "Choose a ZIP evidence pack."
          : "Choose a PDF, DOCX, TXT, Markdown, or HTML file.");
        return;
      }
      if (file.size > maxBytes) {
        showError(
          "The file exceeds the " + (evidencePack ? "100 MB" : "50 MB") + " limit."
        );
        return;
      }
      selectedFile = file;
      const fileSize = file.size < 1024 * 1024
        ? (file.size / 1024).toFixed(1) + " KB"
        : (file.size / 1024 / 1024).toFixed(2) + " MB";
      selectedFileLabel.textContent =
        file.name + " · " + fileSize;
    }

    function updateMode() {
      const mode = selectedMode();
      const evidencePack = mode === "evidence-pack";
      weightField.hidden = mode !== "commitment";
      profileField.hidden = mode !== "ai-revisability";
      scopeField.hidden = mode !== "ai-revisability";
      fileInput.accept = evidencePack ? ".zip" : ".pdf,.docx,.txt,.md,.markdown,.html,.htm";
      fileHelp.textContent = evidencePack
        ? "ZIP containing one manifest.yaml plus policy and evidence files · maximum 100 MB compressed and 200 MB uncompressed"
        : "PDF with a text layer, DOCX, TXT, Markdown, or HTML · maximum 50 MB · maximum 100 pages";
      selectedFile = null;
      fileInput.value = "";
      selectedFileLabel.textContent = "No file selected.";
      modeNote.textContent = mode === "ai-revisability"
        ? "Reviews 28 core written controls plus profile-specific safeguards. It reviews documents and evidence, not an AI system's actual behaviour."
        : evidencePack
          ? "Verifies declared hashes, dates, issuers, artifact compatibility, and proposes evidence-grade upgrades for human confirmation."
          : "Commitment mode extracts ESG and climate promises and scores their written structure.";
    }

    function positionLabel(evidence) {
      if (!evidence) return "position unavailable";
      if (evidence.page_number != null) return "page " + evidence.page_number;
      return "paragraph " + evidence.paragraph_index;
    }

    function evidenceBlocks(evidence) {
      if (!evidence || !evidence.length) {
        return '<p class="muted">No supporting text located.</p>';
      }
      return evidence.map((item) =>
        '<div class="evidence"><p>' + escapeHtml(item.excerpt || item.text) +
        '</p><p class="muted">' + escapeHtml(positionLabel(item)) +
        (item.section ? " · " + escapeHtml(item.section) : "") +
        '</p></div>'
      ).join("");
    }

    function reportHeader(report) {
      const reportLabel = report.report_type === "recursive-freedom"
        ? "AI Alignment Revisability Audit (legacy policy-structure mode)"
        : report.report_type === "ai-alignment-revisability"
          ? "AI Alignment Revisability Audit"
          : "ESG / Climate Commitment Audit";
      return '<div class="card"><p class="eyebrow">' +
        escapeHtml(reportLabel) +
        '</p><h2>' + escapeHtml(report.document.filename) + '</h2>' +
        '<p class="muted">Generated ' + escapeHtml(report.generated_at) +
        ' · SHA-256 ' + escapeHtml(report.document.sha256) +
        (report.scope ? ' · Scope ' + escapeHtml(report.scope) : '') +
        '</p></div>';
    }

    function renderGovernanceReport(report) {
      const summary = report.summary;
      let html = reportHeader(report);
      html += '<div class="grid">';
      html += '<div class="card"><strong>' + escapeHtml(summary.present_count) + '</strong><br>Present</div>';
      html += '<div class="card"><strong>' + escapeHtml(summary.partial_count) + '</strong><br>Partial</div>';
      html += '<div class="card"><strong>' + escapeHtml(summary.missing_count) + '</strong><br>Missing</div>';
      html += '</div>';
      if (summary.document_warnings && summary.document_warnings.length) {
        html += '<div class="notice"><strong>Risk language found</strong><ul>' +
          summary.document_warnings.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") +
          '</ul></div>';
      }
      html += report.checks.map((check) =>
        '<div class="report-card"><p><span class="status-pill status-' + escapeHtml(check.status) + '">' +
        escapeHtml(check.status) + '</span></p><h3>' + escapeHtml(check.label) +
        '</h3><p>' + escapeHtml(check.note) + '</p>' + evidenceBlocks(check.evidence) + '</div>'
      ).join("");
      if (report.recommendations && report.recommendations.length) {
        html += '<div class="card"><h3>Suggested next steps</h3><ul>' +
          report.recommendations.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") +
          '</ul></div>';
      }
      html += '<div class="notice"><strong>Scope boundary</strong><p>' + escapeHtml(report.disclaimer) + '</p></div>';
      return html;
    }

    function renderRevisabilityReport(report) {
      const summary = report.summary;
      let html = reportHeader(report);
      html += '<div class="grid">';
      html += '<div class="card"><strong>' + escapeHtml(summary.check_count) + '</strong><br>Checks</div>';
      html += '<div class="card"><strong>' + escapeHtml(summary.documented_count) + '</strong><br>Documented</div>';
      html += '<div class="card"><strong>' + escapeHtml(summary.asserted_count) + '</strong><br>Asserted only</div>';
      html += '<div class="card"><strong>' + escapeHtml(summary.absent_count) + '</strong><br>Absent</div>';
      html += '<div class="card"><strong>' + escapeHtml(summary.contradicted_count) + '</strong><br>Contradicted</div>';
      html += '</div>';
      if (report.warnings && report.warnings.length) {
        html += '<div class="notice"><strong>Risk warnings</strong><ul>' +
          report.warnings.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") +
          '</ul></div>';
      }
      html += (report.dimensions || []).map((dimension) => {
        const checks = (dimension.checks || []).map((check) => {
          const artifacts = check.required_artifacts && check.required_artifacts.length
            ? '<h4>Evidence still required</h4><ul>' +
              check.required_artifacts.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") +
              '</ul>'
            : "";
          return '<div class="report-card"><p><span class="status-pill status-' +
            escapeHtml(check.grade) + '">' + escapeHtml(check.grade.replaceAll("_", " ")) +
            '</span></p><h3>' + escapeHtml(check.label) + '</h3><p>' +
            escapeHtml(check.rationale) + '</p>' + evidenceBlocks(check.evidence) +
            artifacts +
            (check.recommendation
              ? '<p class="muted"><strong>Recommendation:</strong> ' + escapeHtml(check.recommendation) + '</p>'
              : "") +
            '</div>';
        }).join("");
        return '<section><h2>' + escapeHtml(dimension.label) + '</h2>' + checks + '</section>';
      }).join("");
      if (report.recommendations && report.recommendations.length) {
        html += '<div class="card"><h3>Priority recommendations</h3><ul>' +
          report.recommendations.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") +
          '</ul></div>';
      }
      if (report.evidence_requests && report.evidence_requests.length) {
        html += '<div class="card"><h3>Evidence request list</h3><ul>' +
          report.evidence_requests.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") +
          '</ul></div>';
      }
      html += '<div class="notice"><strong>Claim boundary</strong><p>' +
        escapeHtml(report.disclaimer) + '</p></div>';
      return html;
    }

    function renderEvidencePackReport(report) {
      let html = '<div class="card"><p class="eyebrow">AI Revisability Evidence Pack</p>' +
        '<h2>' + escapeHtml(report.organization) + '</h2>' +
        '<p class="muted">Base document: ' + escapeHtml(report.base_document) +
        ' · generated ' + escapeHtml(report.generated_at) + '</p></div>';
      html += '<div class="grid">';
      html += '<div class="card"><strong>' + escapeHtml(report.artifact_inventory.length) + '</strong><br>Artifacts checked</div>';
      html += '<div class="card"><strong>' + escapeHtml(report.promotions.length) + '</strong><br>Grade proposals</div>';
      html += '<div class="card"><strong>' + escapeHtml(report.unresolved_controls.length) + '</strong><br>Remaining gaps</div>';
      html += '<div class="card"><strong>' + escapeHtml(report.warnings.length) + '</strong><br>Warnings</div>';
      html += '</div>';

      html += '<section><h2>Artifact inventory</h2>' +
        report.artifact_inventory.map((item) => {
          const hashStatus = item.hash_matches === true
            ? "matched"
            : item.hash_matches === false
              ? "mismatch"
              : "not pinned";
          return '<div class="report-card"><h3>' + escapeHtml(item.path) + '</h3>' +
            '<p><span class="status-pill">' + escapeHtml(item.artifact_type) +
            '</span> · issuer ' + escapeHtml(item.issuer || "missing") +
            ' · issued ' + escapeHtml(item.issued_at || "missing") +
            ' · hash ' + escapeHtml(hashStatus) + '</p>' +
            '<p class="muted">E3 eligible: ' +
            (item.eligible_for_operational_evidence ? "yes" : "no") +
            (item.warnings.length ? ' · ' + escapeHtml(item.warnings.join("; ")) : "") +
            '</p></div>';
        }).join("") + '</section>';

      html += '<section><h2>Proposed grade promotions</h2>' +
        (report.promotions.length
          ? report.promotions.map((item) =>
              '<div class="report-card"><h3>' + escapeHtml(item.check_key) + '</h3>' +
              '<p><span class="status-pill">' + escapeHtml(item.baseline_grade) +
              '</span> → <span class="status-pill">' + escapeHtml(item.proposed_grade) +
              '</span></p><p>' + escapeHtml(item.rationale) + '</p>' +
              '<p class="muted">Supporting artifacts: ' +
              escapeHtml(item.supporting_artifacts.join(", ")) + '</p>' +
              '<p class="muted"><strong>Human confirmation required:</strong> ' +
              (item.requires_human_confirmation ? "yes" : "no") + '</p></div>'
            ).join("")
          : '<p class="muted">No promotion was proposed.</p>') +
        '</section>';

      html += '<section><h2>Remaining evidence gaps</h2>' +
        (report.unresolved_controls.length
          ? '<ul>' + report.unresolved_controls.map((item) =>
              '<li><strong>' + escapeHtml(item.check_key) + '</strong> (' +
              escapeHtml(item.baseline_grade) + '): needs ' +
              escapeHtml(item.missing_artifact_types.join(", ")) + '</li>'
            ).join("") + '</ul>'
          : '<p class="muted">No mapped gap remains.</p>') +
        '</section>';

      if (report.warnings.length) {
        html += '<div class="notice"><strong>Warnings</strong><ul>' +
          report.warnings.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") +
          '</ul></div>';
      }
      html += '<div class="notice"><strong>Claim boundary</strong><p>' +
        escapeHtml(report.disclaimer) + '</p></div>';
      return html;
    }

    function renderCommitmentReport(report) {
      const summary = report.summary;
      let html = reportHeader(report);
      html += '<div class="grid">';
      html += '<div class="card"><strong>' + escapeHtml(summary.commitment_count) + '</strong><br>Commitments detected</div>';
      html += '<div class="card"><strong>' +
        (summary.average_crv == null ? "N/A" : Number(summary.average_crv).toFixed(3)) +
        '</strong><br>Average CRV structure score</div>';
      html += '</div>';
      if (summary.document_warnings && summary.document_warnings.length) {
        html += '<div class="notice"><strong>Document warnings</strong><ul>' +
          summary.document_warnings.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") +
          '</ul></div>';
      }
      html += report.commitments.map((item) => {
        const dimensions = (item.dimensions || []).map((dimension) =>
          '<li><strong>' + escapeHtml(dimension.label) + '</strong>: ' +
          Number(dimension.score).toFixed(3) + '</li>'
        ).join("");
        return '<div class="report-card"><h3>' + escapeHtml(item.commitment_id) +
          ' · ' + escapeHtml(item.subcategory) + '</h3>' +
          '<p><span class="status-pill">' + escapeHtml(item.category) +
          '</span> CRV <strong>' + Number(item.crv_score).toFixed(3) +
          '</strong> · ' + escapeHtml(item.grade) + '</p>' +
          evidenceBlocks([item.evidence]) +
          '<h4>Structure dimensions</h4><ul>' + dimensions + '</ul>' +
          (item.warnings && item.warnings.length
            ? '<h4>Warnings</h4><ul>' + item.warnings.map((warning) => '<li>' + escapeHtml(warning) + '</li>').join("") + '</ul>'
            : "") +
          (item.recommendations && item.recommendations.length
            ? '<h4>Suggested text improvements</h4><ul>' + item.recommendations.map((recommendation) => '<li>' + escapeHtml(recommendation) + '</li>').join("") + '</ul>'
            : "") +
          '</div>';
      }).join("");
      html += '<div class="notice"><strong>Scope boundary</strong><p>' + escapeHtml(report.disclaimer) + '</p></div>';
      return html;
    }

    function renderReport(report) {
      currentReport = report;
      reportContent.innerHTML = report.report_type === "recursive-freedom"
        ? renderGovernanceReport(report)
        : report.report_type === "ai-alignment-revisability"
          ? renderRevisabilityReport(report)
          : report.report_type === "ai-revisability-evidence-pack"
            ? renderEvidencePackReport(report)
          : renderCommitmentReport(report);
      reportSection.hidden = false;
      reportSection.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    async function pollJob(jobId, generation) {
      const started = Date.now();
      while (generation === pollGeneration && Date.now() - started < 10 * 60 * 1000) {
        await sleep(2500);
        if (generation !== pollGeneration) return;
        const response = await apiFetch("/v1/audits/" + encodeURIComponent(jobId), { method: "GET" });
        const job = await responsePayload(response);
        if (!response.ok) throw new Error(errorMessage(job, response.status));
        runStatus.textContent = "Job " + job.status + " · attempt " + job.attempts + " · elapsed " +
          Math.round((Date.now() - started) / 1000) + "s";
        if (job.status === "completed") {
          const reportResponse = await apiFetch(
            "/v1/audits/" + encodeURIComponent(jobId) + "/report",
            { method: "GET" }
          );
          const report = await responsePayload(reportResponse);
          if (!reportResponse.ok) throw new Error(errorMessage(report, reportResponse.status));
          renderReport(report);
          runStatus.textContent = "Audit complete.";
          cancelCurrent.hidden = false;
          await loadAccount();
          return;
        }
        if (job.status === "failed" || job.status === "cancelled") {
          throw new Error(job.error || "The audit did not complete.");
        }
      }
      if (generation === pollGeneration) {
        throw new Error("The audit is taking longer than expected. Keep this page open and retry later.");
      }
    }

    async function runAudit() {
      clearError();
      if (!apiKey) {
        showError("Connect your API key before running an audit.");
        return;
      }
      if (!selectedFile) {
        showError("Choose a document first.");
        return;
      }
      const mode = selectedMode();
      runButton.disabled = true;
      reportSection.hidden = true;
      currentReport = null;
      currentJobId = null;
      runStatus.textContent = "Uploading " + selectedFile.name + "...";
      try {
        const response = await apiFetch("/v1/audits", {
          method: "POST",
          headers: {
            "Content-Type": selectedFile.type || "application/octet-stream",
            "X-ESG-Filename": encodeURIComponent(selectedFile.name),
            "X-ESG-Weights": mode === "commitment" ? $("weights").value : "default",
            "X-ESG-Mode": mode,
            "X-ESG-Profile": mode === "ai-revisability" ? reviewProfile.value : "general",
            "X-ESG-Scope": mode === "ai-revisability" ? governanceScope.value : "single_system"
          },
          body: selectedFile
        });
        const payload = await responsePayload(response);
        if (!response.ok) throw new Error(errorMessage(payload, response.status));
        currentJobId = payload.id;
        cancelCurrent.hidden = false;
        pollGeneration += 1;
        const generation = pollGeneration;
        runStatus.textContent = "Queued. The document will be processed asynchronously.";
        await pollJob(currentJobId, generation);
      } catch (error) {
        showError(error.message || String(error));
        runStatus.textContent = "Audit stopped.";
      } finally {
        runButton.disabled = false;
      }
    }

    async function deleteCurrentJob() {
      if (!currentJobId || !apiKey) return;
      if (!window.confirm("Delete this job and its stored report? This does not restore monthly quota.")) return;
      const response = await apiFetch(
        "/v1/audits/" + encodeURIComponent(currentJobId),
        { method: "DELETE" }
      );
      if (!response.ok) {
        const payload = await responsePayload(response);
        showError(errorMessage(payload, response.status));
        return;
      }
      pollGeneration += 1;
      currentJobId = null;
      currentReport = null;
      reportSection.hidden = true;
      cancelCurrent.hidden = true;
      runStatus.textContent = "Job and stored report deleted.";
      await loadAccount();
    }

    function downloadText(filename, text, contentType) {
      const blob = new Blob([text], { type: contentType });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }

    function csvCell(value) {
      const text = String(value == null ? "" : value).replace(/"/g, '""');
      return '"' + text + '"';
    }

    function downloadJson() {
      if (!currentReport || !currentJobId) return;
      downloadText(currentJobId + ".json", JSON.stringify(currentReport, null, 2), "application/json");
    }

    function downloadCsv() {
      if (!currentReport || !currentJobId) return;
      const rows = [];
      if (currentReport.report_type === "ai-revisability-evidence-pack") {
        rows.push(["Mode", "Control", "Baseline", "Proposed", "Artifacts", "Human confirmation"]);
        currentReport.promotions.forEach((item) => {
          rows.push([
            "evidence-pack",
            item.check_key,
            item.baseline_grade,
            item.proposed_grade,
            item.supporting_artifacts.join("; "),
            item.requires_human_confirmation ? "required" : "no"
          ]);
        });
      } else if (currentReport.report_type === "recursive-freedom") {
        rows.push(["Mode", "Check", "Status", "Note", "Evidence", "Page or paragraph"]);
        currentReport.checks.forEach((check) => {
          const first = check.evidence && check.evidence[0];
          rows.push([
            "recursive-freedom",
            check.label,
            check.status,
            check.note,
            first ? first.excerpt || first.text : "",
            first ? positionLabel(first) : ""
          ]);
        });
      } else if (currentReport.report_type === "ai-alignment-revisability") {
        rows.push(["Mode", "Dimension", "Check", "Grade", "Rationale", "Evidence", "Page or paragraph"]);
        currentReport.dimensions.forEach((dimension) => {
          dimension.checks.forEach((check) => {
            const first = check.evidence && check.evidence[0];
            rows.push([
              "ai-revisability",
              dimension.label,
              check.label,
              check.grade,
              check.rationale,
              first ? first.excerpt || first.text : "",
              first ? positionLabel(first) : ""
            ]);
          });
        });
      } else {
        rows.push(["Mode", "Commitment ID", "Category", "Subcategory", "CRV", "Grade", "Evidence", "Page or paragraph"]);
        currentReport.commitments.forEach((item) => {
          rows.push([
            "commitment",
            item.commitment_id,
            item.category,
            item.subcategory,
            item.crv_score,
            item.grade,
            item.evidence ? item.evidence.excerpt || item.evidence.text : "",
            positionLabel(item.evidence)
          ]);
        });
      }
      const csv = rows.map((row) => row.map(csvCell).join(",")).join("\\r\\n");
      downloadText(currentJobId + ".csv", csv, "text/csv;charset=utf-8");
    }

    connectForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      await connectWithKey(apiKeyInput.value);
    });
    $("forget-key").addEventListener("click", () => forgetKey(true));
    document.querySelectorAll('input[name="audit-mode"]').forEach((input) =>
      input.addEventListener("change", updateMode)
    );
    dropzone.addEventListener("click", () => fileInput.click());
    dropzone.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        fileInput.click();
      }
    });
    fileInput.addEventListener("change", () => chooseFile(fileInput.files[0]));
    ["dragenter", "dragover"].forEach((name) =>
      dropzone.addEventListener(name, (event) => {
        event.preventDefault();
        dropzone.classList.add("active");
      })
    );
    ["dragleave", "drop"].forEach((name) =>
      dropzone.addEventListener(name, (event) => {
        event.preventDefault();
        dropzone.classList.remove("active");
      })
    );
    dropzone.addEventListener("drop", (event) => chooseFile(event.dataTransfer.files[0]));
    runButton.addEventListener("click", runAudit);
    cancelCurrent.addEventListener("click", deleteCurrentJob);
    $("delete-report").addEventListener("click", deleteCurrentJob);
    $("download-json").addEventListener("click", downloadJson);
    $("download-csv").addEventListener("click", downloadCsv);
    const requestedMode = new URLSearchParams(location.search).get("mode");
    if (requestedMode) {
      const requestedInput = document.querySelector(
        'input[name="audit-mode"][value="' + CSS.escape(requestedMode) + '"]'
      );
      if (requestedInput) requestedInput.checked = true;
    }
    updateMode();
    if (apiKey) {
      apiKeyInput.value = apiKey;
      loadAccount().catch((error) => {
        setMessage(accountMessage, error.message || String(error), true);
      });
    }
  </script>`,
  "en",
);

export const privacyPage = page(
  "Privacy Policy | ICS Audit Tools",
  `<article>
    <p class="eyebrow">ICS-TEC / PRIVACY</p>
    <h1>Privacy Policy</h1>
    <p><strong>Effective date:</strong> 27 November 2026</p>
    <p class="notice"><strong>Plain-language summary.</strong> We process the account information needed to provide the service and the documents you deliberately submit for analysis. We do not sell customer data or use customer documents to train general AI models. Source uploads are deleted after success or final failure; reports normally expire after seven days.</p>

    <h2>1. Controller and contact</h2>
    <p>The service is operated by <strong>Xue Zhi Xin (ICS-TEC)</strong>, an independent operator based in the People's Republic of China. Privacy requests and complaints may be sent to <a href="mailto:members@ics-studies.org">members@ics-studies.org</a>.</p>

    <h2>2. Scope and roles</h2>
    <p>This policy covers account, activation, support, security and usage data processed by ICS-TEC. For documents and personal information that a business customer submits to the audit service, the customer is normally the data controller and ICS-TEC acts as its processor or service provider. Those customers should contact ICS-TEC if they require a data-processing agreement.</p>
    <p>Gumroad and its payment providers handle checkout, payment credentials, taxes and subscription administration under their own terms and privacy notices. ICS-TEC does not receive full card numbers or payment verification codes.</p>

    <h2>3. Information we process</h2>
    <ul>
      <li>Account and activation data: organization name, plan, license status, usage period, API-key prefix and an irreversible API-key hash.</li>
      <li>Submitted content: uploaded PDF, DOCX, TXT, Markdown, HTML, Monitor JSON or evidence/exit-assurance ZIP files; file metadata; extracted text; evidence locations; generated reports and job status.</li>
      <li>Billing identifiers: Gumroad customer, sale, subscription, refund, cancellation and webhook identifiers. License keys are encrypted before storage when needed for status checks.</li>
      <li>Technical data: request time, coarse region, error and performance logs, security events, IP-derived network information and device/browser information made available by the network or browser.</li>
      <li>Support communications that you send to us.</li>
    </ul>
    <p>Do not submit identity documents, payment credentials, medical records, children's data, special-category data or unrelated highly sensitive personal information.</p>

    <h2>4. Purposes and legal bases</h2>
    <p>Depending on the applicable law, we process information to perform the contract, take steps at your request before a contract, comply with legal obligations, protect the service and other users, improve reliability, and pursue legitimate interests that do not override your rights. Where consent is the required basis, we will request it separately and you may withdraw it.</p>
    <p>We do not use customer documents or reports to train general-purpose AI models. We do not sell personal information or share it for cross-context behavioural advertising.</p>

    <h2>5. Retention and deletion</h2>
    <ul>
      <li>Source uploads: deleted after successful processing or final failure, subject to backup and security delay.</li>
      <li>Generated reports: normally deleted after seven days or earlier when you request deletion.</li>
      <li>Terminal job metadata: normally deleted after 180 days.</li>
      <li>Billing, tax, fraud-prevention and security records: retained for the period required by applicable law or reasonably necessary to establish or defend legal claims.</li>
      <li>Support messages and deletion evidence: retained only as reasonably necessary to handle the request and demonstrate compliance.</li>
    </ul>
    <p>Some service providers may keep short-lived operational backups or logs under their own retention rules. We may retain information when required by law, a court, a regulator or a valid legal hold.</p>

    <h2>6. Service providers and international processing</h2>
    <p>The service uses Cloudflare for hosting, networking, storage, queues, security and compute, and Gumroad and its payment or payout providers for checkout and subscription administration. These providers may act as processors, service providers or independent controllers depending on the function and their terms.</p>
    <p>Cloud infrastructure is global. Information may therefore be processed outside your country. Where required, transfers are supported by an adequacy decision, standard contractual clauses, the UK International Data Transfer Addendum, contractual safeguards, necessity for the requested service or another lawful transfer mechanism. A concise subprocessor list is available on request.</p>

    <h2>7. Security</h2>
    <p>We use HTTPS, tenant-scoped access, one-time API-key disclosure, key hashes, private object storage, short report lifetimes, upload limits and access controls. No internet service can guarantee absolute security. You are responsible for protecting your API key and for ensuring that you have authority to submit each document.</p>

    <h2>8. Cookies and browser storage</h2>
    <p>The current workbench does not use advertising cookies. It may use essential browser session storage to keep an API key in the current tab and limited security-related storage or logs. Disabling essential storage may prevent the workbench from operating.</p>

    <h2>9. Your rights</h2>
    <p>Subject to applicable law, you may request access, correction, deletion, restriction, portability, objection to certain processing, withdrawal of consent, or information about recipients and transfers. California, UK, EEA, Chinese and other jurisdictions provide different rights and exceptions.</p>
    <p>Send requests to <a href="mailto:members@ics-studies.org">members@ics-studies.org</a>. We may request reasonable verification. You may also complain to your local data-protection or consumer authority. If a business customer controls the submitted data, direct the request to that customer where appropriate and we will assist it.</p>

    <h2>10. Automated analysis</h2>
    <p>The service classifies documents and produces evidence-linked findings. It does not make legal, employment, credit, insurance, immigration, educational, political or other high-impact decisions about an individual. A qualified person must review source documents and outputs before relying on them.</p>

    <h2>11. Children and professional use</h2>
    <p>The service is intended for organisations and professional users aged 18 or over. It is not directed to children, and you must not submit children's personal information or use the service to evaluate a child.</p>

    <h2>12. Changes</h2>
    <p>We may update this policy to reflect changes in the service, providers or law. Material changes will be posted on this page with a new effective date. This policy is periodically reviewed, but it is not a substitute for jurisdiction-specific legal advice.</p>
    <nav><a href="/">Home</a><a href="/terms">Terms of Service</a></nav>
  </article>`,
  "en",
);

export const termsPage = page(
  "Terms of Service | ICS Audit Tools",
  `<article>
    <p class="eyebrow">ICS-TEC / TERMS</p>
    <h1>Terms of Service</h1>
    <p><strong>Effective date:</strong> 27 November 2026</p>
    <p class="notice"><strong>Key limitation.</strong> These tools review documented structure and submitted evidence. They do not certify AI safety, legal compliance, audit assurance, investment merit, the truth of a commitment or whether an organisation is engaged in greenwashing.</p>

    <h2>1. Who provides the service</h2>
    <p>The service is provided by <strong>Xue Zhi Xin (ICS-TEC)</strong>, an independent operator based in the People's Republic of China. Contact: <a href="mailto:members@ics-studies.org">members@ics-studies.org</a>.</p>

    <h2>2. Acceptance and eligibility</h2>
    <p>By purchasing, activating or using the service, you agree to these terms. You must be at least 18 and, when acting for an organisation, authorised to bind that organisation. If you do not agree, do not use the service.</p>

    <h2>3. Service scope</h2>
    <p>AI Alignment Revisability Audit reviews written AI governance, compares approved snapshots, and assesses submitted evidence or exit-assurance packs. Monitor output identifies textual change and evidence prompts; Exit Assurance distinguishes written rights from tested operating evidence. ESG Commitment Audit extracts sustainability or climate commitments and assesses their observable, enforceable and revisable structure. Outputs may be incomplete, uncertain or wrong and must be reviewed against the source.</p>
    <p>The service is document-analysis and decision-support software. It is not a statutory audit, assurance engagement, model-safety evaluation, legal opinion, tax or investment advice, compliance certificate, due-diligence conclusion or finding of misconduct.</p>

    <h2>4. Account, license and API key</h2>
    <p>A paid plan provides the access stated on the product page for one organisation. Keep the Gumroad license key and generated API key confidential. You are responsible for activity performed with your key. Notify us promptly if you believe it has been compromised. Plans and reports may not be shared to circumvent organisation, usage or technical limits.</p>

    <h2>5. Customer content</h2>
    <p>You retain ownership of content you upload. You grant ICS-TEC a limited licence to host, copy, parse and analyse that content solely to provide the requested service, secure the service, support you and comply with law. You represent that you have the rights, notices and lawful basis needed to submit the content.</p>
    <p>Do not upload illegal content, payment credentials, identity documents, medical records, children's data, unrelated special-category information or confidential material that you are not authorised to disclose.</p>

    <h2>6. Human review and outputs</h2>
    <p>You are responsible for reviewing findings, evidence, uncertainty and source text before making a decision or publishing a conclusion. Do not describe an output as a legal opinion, audit opinion, certification, safety approval or evidence that a commitment was fulfilled. Do not use the service to evaluate an individual's personality, political views, employment, credit, insurance, education, immigration status or legal liability.</p>

    <h2>7. Acceptable use</h2>
    <p>You must not attack or disrupt the service; bypass quotas, authentication or tenant isolation; access another customer's reports; upload malware; infringe intellectual-property or privacy rights; impersonate another person; generate misleading audit claims; or use the service in violation of law. We may restrict or suspend access to protect users, infrastructure, rights or legal compliance.</p>

    <h2>8. Third-party services</h2>
    <p>Checkout, payment, taxes, receipts and subscription administration are provided through Gumroad and its providers under their own terms. Cloudflare and other infrastructure providers support hosting and security. ICS-TEC is not responsible for a third party's independent acts, but will take reasonable steps within its control to address verified billing or service problems.</p>

    <h2 id="refunds">9. Prices, renewals, cancellation and refunds</h2>
    <p>Current public founding prices are US$99 per month for AI Alignment Revisability Audit and US$29 per month for ESG Commitment Audit, each limited to the first 20 customer organisations while capacity remains. Each plan includes up to 100 jobs per month and the limits stated on the product page. Taxes are displayed or collected according to the checkout process.</p>
    <p>Subscriptions renew monthly until cancelled. Cancel future renewal through the Gumroad purchase or library page. Cancellation stops the next renewal; access continues through the end of the paid billing period unless the account is separately suspended for misuse, security or legal reasons.</p>
    <p>The first paid subscription includes a 14-day fair-use refund guarantee. A full refund is available when the request is made within 14 days of the initial purchase, no more than two non-failed audit jobs have been accepted for processing, and no evidence-pack, Monitor or Exit Assurance review has started. Acceptance of a third non-failed audit job, or acceptance of an evidence, Monitor or Exit review, ends refund eligibility. Jobs that fail because of an ICS system error do not count toward the limit and restore the used quota. Uploaded customer content and completed reports are not a basis for withholding a refund that is otherwise eligible under this policy.</p>
    <p>Evidence-pack reviews, bespoke professional services and separately signed work may have different written acceptance and cancellation terms. Nothing in these terms removes a refund, cancellation, conformity, withdrawal or other right that applicable consumer law does not allow us to exclude.</p>

    <h2>10. Availability, changes and termination</h2>
    <p>The service is provided on an as-available basis, without a service-level guarantee unless a separate written agreement states otherwise. We may maintain, update, limit or discontinue features for security, law, capacity or product reasons. We may suspend or terminate access for serious misuse, non-payment, security risk or legal requirement. Where appropriate, we will give reasonable notice and preserve rights that cannot lawfully be removed.</p>

    <h2>11. Intellectual property</h2>
    <p>Open-source code is licensed under Apache License 2.0. Formal or normative materials are licensed under the terms identified with those materials, including CC BY-SA 4.0 where marked. ICS-TEC retains rights in the hosted service, product presentation, proprietary rules, calibration assets, brand and documentation that are not expressly licensed. No trademark licence is granted except as stated in a separate brand policy.</p>

    <h2>12. Disclaimers</h2>
    <p>To the maximum extent permitted by law, the service is provided without implied warranties of merchantability, fitness for a particular purpose, non-infringement, accuracy or uninterrupted availability. We do not warrant that an audit will find every relevant statement or control, or that a document is complete, truthful, lawful or safe.</p>

    <h2>13. Responsibility and liability</h2>
    <p>To the maximum extent permitted by law, neither party is liable for indirect, incidental, special or consequential loss, lost profits, lost goodwill or loss arising from a decision made solely from an automated output. ICS-TEC's aggregate liability arising from the service will not exceed the greater of the amount you paid to ICS-TEC during the 12 months before the event giving rise to the claim or US$100.</p>
    <p>Nothing in these terms excludes liability that cannot lawfully be excluded, including mandatory consumer rights. You are responsible for claims arising from content you were not authorised to submit or from your unlawful use of the service.</p>

    <h2>14. Governing law and disputes</h2>
    <p>These terms are governed by the laws of the People's Republic of China, without prejudice to mandatory protections available in your country of residence. Subject to any non-waivable consumer forum right, the competent courts at ICS-TEC's principal place of business in the People's Republic of China have exclusive jurisdiction. Before starting proceedings, please contact us so that we can try to resolve the issue.</p>

    <h2>15. General</h2>
    <p>If a provision is unenforceable, it will be limited to the minimum extent necessary and the remaining terms will continue. A failure to enforce a term is not a waiver. You may not assign your rights without our consent. We may assign these terms with a business or service operation while preserving accrued rights. These terms and the linked privacy policy form the agreement about the hosted service, alongside any mandatory Gumroad terms and any separately signed agreement.</p>

    <h2>16. Contact</h2>
    <p>Questions, notices and complaints: <a href="mailto:members@ics-studies.org">members@ics-studies.org</a>.</p>
    <p class="muted">These terms are written for a small international software service. They are periodically reviewed, but they are not a substitute for advice from a qualified lawyer in the operator's or customer's jurisdiction.</p>
    <nav><a href="/">Home</a><a href="/privacy">Privacy Policy</a></nav>
  </article>`,
  "en",
);

export function activationPageFor(product: "esg" | "ai"): string {
  const offer =
    product === "ai"
      ? {
          name: "AI Alignment Revisability Audit — Founding Team",
          price: "US$99/month",
          limit: "100 policy or evidence-pack jobs per month",
          productPath: "/ai-revisability-audit",
          checkoutUrl:
            "https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit",
        }
      : {
          name: "ESG Commitment Audit — Founding Small Team",
          price: "US$29/month",
          limit: "100 audited documents per month",
          productPath: "/",
          checkoutUrl:
            "https://icsstudies.gumroad.com/l/esg-commitment-audit",
        };
  return page(
    "Activate API access | ICS-TEC",
    `<article>
    <p class="eyebrow">ICS-TEC / PRODUCT ACTIVATION</p>
    <h1>Activate your API access</h1>
    <p><strong>${offer.name}</strong><br>${offer.price} · ${offer.limit} · one organization · first 20 customer organizations.</p>
    <p>Enter the Gumroad license key from your purchase receipt and the organization name you want to use.</p>
    <p class="muted">Need to purchase first? <a href="${offer.checkoutUrl}" rel="noopener">Open the Gumroad product page</a>.</p>
    <p class="notice"><strong>Important:</strong> your ICS API key is displayed only once. Store it in a password manager and never publish it.</p>
    <form id="activation-form">
      <p>
        <label for="license-key">Gumroad license key</label><br>
        <input id="license-key" name="license_key" autocomplete="off" required maxlength="200" style="width:100%;box-sizing:border-box;padding:12px;margin-top:6px">
      </p>
      <p>
        <label for="organization-name">Organization name</label><br>
        <input id="organization-name" name="organization_name" required maxlength="160" style="width:100%;box-sizing:border-box;padding:12px;margin-top:6px">
      </p>
      <button id="activate-button" type="submit" style="padding:12px 20px;border:0;border-radius:8px;background:#0f766e;color:#fff;font-weight:700;cursor:pointer">Activate API key</button>
    </form>
    <div id="result" aria-live="polite" style="margin-top:24px"></div>
    <noscript><p class="notice">JavaScript is required for secure activation.</p></noscript>
    <p class="muted">The first paid subscription includes a 14-day fair-use refund guarantee if no more than two non-failed audit jobs have been accepted and no evidence, Monitor or Exit Assurance review has started. Read the <a href="${offer.productPath}">product scope</a> and <a href="/terms#refunds">refund terms</a> before purchase.</p>
    <nav><a href="${offer.productPath}">Return to product</a><a href="/terms">Terms</a><a href="/privacy">Privacy</a></nav>
  </article>
  <script>
    const form = document.getElementById("activation-form");
    const result = document.getElementById("result");
    const button = document.getElementById("activate-button");
    const product = ${JSON.stringify(product)};
    function escapeHtml(value) {
      return String(value).replace(/[&<>"']/g, (character) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      })[character]);
    }
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      result.innerHTML = "";
      button.disabled = true;
      button.textContent = "Verifying...";
      try {
        const response = await fetch("/v1/billing/gumroad/redeem", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({
            license_key: document.getElementById("license-key").value.trim(),
            organization_name: document.getElementById("organization-name").value.trim(),
            product
          })
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || "Activation failed");
        result.innerHTML = '<div class="notice"><strong>Activation complete.</strong><p>Copy this API key now. It will not be shown again.</p><pre style="white-space:pre-wrap;word-break:break-all;background:#102a43;color:#fff;padding:16px;border-radius:8px">' + escapeHtml(payload.api_key) + '</pre><p>Plan: ' + escapeHtml(payload.plan) + '<br>Monthly limit: ' + escapeHtml(payload.monthly_document_limit) + ' documents</p></div>';
      } catch (error) {
        result.innerHTML = '<div class="notice"><strong>Could not activate.</strong><p>' + escapeHtml(error.message) + '</p></div>';
      } finally {
        button.disabled = false;
        button.textContent = "Activate API key";
      }
    });
  </script>`,
    "en",
  );
}

export function htmlResponse(
  body: string,
  status = 200,
  options: { allowInlineScript?: boolean } = {},
): Response {
  const scriptPolicy = options.allowInlineScript ? "'unsafe-inline'" : "'none'";
  return new Response(body, {
    status,
    headers: {
      "content-type": "text/html; charset=utf-8",
      "cache-control": "public, max-age=300",
      "x-content-type-options": "nosniff",
      "referrer-policy": "no-referrer",
      "content-security-policy":
        `default-src 'none'; style-src 'unsafe-inline'; script-src ${scriptPolicy}; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`,
    },
  });
}
