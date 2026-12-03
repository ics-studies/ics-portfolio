import assert from "node:assert/strict";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import test from "node:test";

import { callTool, handleMessage } from "./server.mjs";

const originalFetch = globalThis.fetch;
const MIT_ARBITER_TOOLS = [
  "assess_mit_arbiter_bundle",
  "compare_mit_arbiter_bundles",
  "run_mit_arbiter_pressure_tests",
  "get_mit_arbiter_capabilities",
];

function setProduct(product) {
  process.env.ICS_PRODUCT = product;
  process.env.ICS_AUDIT_API_KEY = "test_live_key";
}

function jsonResponse(payload, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "content-type": "application/json" },
  });
}

test.afterEach(() => {
  globalThis.fetch = originalFetch;
  delete process.env.ICS_PRODUCT;
  delete process.env.ICS_AUDIT_API_KEY;
  delete process.env.ICS_AUDIT_API_URL;
  delete process.env.ICS_PYTHON_BIN;
  delete process.env.ICS_MIT_ARBITER_PYTHONPATH;
});

test("core initializes at version 0.7.0", async () => {
  setProduct("esg");
  const response = await handleMessage({
    jsonrpc: "2.0",
    id: 1,
    method: "initialize",
    params: { protocolVersion: "2025-06-18" },
  });
  assert.equal(response.result.serverInfo.name, "esg-commitment-audit");
  assert.equal(response.result.serverInfo.version, "0.7.0");
});

test("ESG and AI products expose distinct tool schemas", async () => {
  setProduct("esg");
  const esgResponse = await handleMessage({
    jsonrpc: "2.0",
    id: 2,
    method: "tools/list",
  });
  const esgNames = new Set(
    esgResponse.result.tools.map((tool) => tool.name),
  );
  assert.equal(esgNames.has("audit_evidence_pack"), false);
  assert.equal(esgNames.has("get_purchase_options"), true);
  for (const name of MIT_ARBITER_TOOLS) {
    assert.equal(esgNames.has(name), true);
  }

  setProduct("ai");
  const aiResponse = await handleMessage({
    jsonrpc: "2.0",
    id: 3,
    method: "tools/list",
  });
  const aiNames = new Set(aiResponse.result.tools.map((tool) => tool.name));
  assert.equal(aiNames.has("audit_evidence_pack"), true);
  assert.equal(aiNames.has("monitor_from_snapshots"), true);
  assert.equal(aiNames.has("audit_exit_pack"), true);
  for (const name of MIT_ARBITER_TOOLS) {
    assert.equal(aiNames.has(name), true);
  }
  assert.equal(aiNames.has("get_suite_capabilities"), true);
  assert.equal(aiNames.has("get_purchase_options"), true);
  const documentTool = aiResponse.result.tools.find(
    (tool) => tool.name === "audit_document",
  );
  assert.equal(documentTool.inputSchema.properties.mode, undefined);
  assert.equal(
    documentTool.inputSchema.properties.profile.enum.includes("insurance"),
    true,
  );
  assert.equal(
    documentTool.inputSchema.properties.scope.enum.includes("multi_agent"),
    true,
  );
});

test("MIT-Arbiter tools are local read-only capabilities in both plugins", async () => {
  for (const [product, productId, apiKeyFamily] of [
    ["ai", "ai-alignment-revisability-audit", "ai_live_"],
    ["esg", "esg-commitment-audit", "esg_live_"],
  ]) {
    setProduct(product);
    const response = await handleMessage({
      jsonrpc: "2.0",
      id: 30,
      method: "tools/list",
    });
    const tools = new Map(
      response.result.tools.map((tool) => [tool.name, tool]),
    );
    for (const name of MIT_ARBITER_TOOLS) {
      assert.deepEqual(tools.get(name).annotations, {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false,
      });
    }
    const capabilities = await callTool("get_mit_arbiter_capabilities");
    assert.equal(capabilities.network_access, false);
    assert.equal(capabilities.separate_product, false);
    assert.equal(capabilities.record_families.length, 5);
    assert.equal(capabilities.product_context.product_id, productId);
    assert.equal(capabilities.product_context.api_key_family, apiKeyFamily);
    assert.match(capabilities.claim_boundary, /does not prove collusion/);
    assert.equal(
      tools.get("run_mit_arbiter_pressure_tests").inputSchema.properties
        .external_customer_record_used.type,
      "boolean",
    );
  }
});

test("MIT-Arbiter tools reject unsupported paths in both plugins", async () => {
  for (const product of ["ai", "esg"]) {
    setProduct(product);
    await assert.rejects(
      () => callTool("assess_mit_arbiter_bundle", { path: "policy.txt" }),
      /JSON, YAML, or YML/,
    );
  }
});

test("hosted audit tools declare complete interaction annotations", async () => {
  setProduct("esg");
  const response = await handleMessage({
    jsonrpc: "2.0",
    id: 4,
    method: "tools/list",
  });
  const hostedAudits = response.result.tools.filter((tool) =>
    ["audit_document", "audit_text"].includes(tool.name),
  );
  assert.equal(hostedAudits.length, 2);
  for (const tool of hostedAudits) {
    assert.deepEqual(tool.annotations, {
      readOnlyHint: false,
      destructiveHint: false,
      idempotentHint: false,
      openWorldHint: true,
    });
  }
});

test("missing API key produces activation guidance", async () => {
  process.env.ICS_PRODUCT = "ai";
  delete process.env.ICS_AUDIT_API_KEY;
  const response = await handleMessage({
    jsonrpc: "2.0",
    id: 4,
    method: "tools/call",
    params: { name: "get_account", arguments: {} },
  });
  assert.equal(response.result.isError, true);
  assert.match(response.result.content[0].text, /Gumroad/);
  assert.match(response.result.content[0].text, /activate/);
});

test("purchase options are public and return activation steps", async () => {
  process.env.ICS_PRODUCT = "ai";
  delete process.env.ICS_AUDIT_API_KEY;
  globalThis.fetch = async () =>
    jsonResponse({
      offers: [
        {
          product: "ai",
          price_monthly: 99,
          checkout_url: "https://example.com/checkout",
          activation_url: "https://example.com/activate",
        },
      ],
    });
  const options = await callTool("get_purchase_options");
  assert.equal(options.price_monthly, 99);
  assert.equal(options.purchase_steps.length, 5);
});

test("account response identifies plugin compatibility", async () => {
  setProduct("ai");
  globalThis.fetch = async () =>
    jsonResponse({
      plan: "ai-founding-team",
      allowed_audit_modes: ["ai-revisability", "evidence-pack"],
      remaining_documents: 100,
    });
  const account = await callTool("get_account");
  assert.equal(account.plugin_product, "ai");
  assert.equal(account.compatible, true);
  assert.deepEqual(account.expected_modes, ["ai-revisability"]);
});

test("wrong plan is rejected before an upload", async () => {
  setProduct("ai");
  let calls = 0;
  globalThis.fetch = async () => {
    calls += 1;
    return jsonResponse({
      plan: "founding-team",
      allowed_audit_modes: ["commitment", "recursive-freedom"],
    });
  };
  await assert.rejects(
    () => callTool("audit_text", { text: "AI policy", profile: "general" }),
    /cannot run 'ai-revisability'/,
  );
  assert.equal(calls, 1);
});

test("AI text audit performs account preflight and job submission", async () => {
  setProduct("ai");
  const requests = [];
  globalThis.fetch = async (url, options) => {
    requests.push({ url: String(url), method: options.method });
    if (String(url).endsWith("/v1/account")) {
      return jsonResponse({
        plan: "ai-founding-team",
        allowed_audit_modes: ["ai-revisability", "evidence-pack"],
      });
    }
    return jsonResponse(
      {
        id: "job_test",
        status: "queued",
        audit_mode: "ai-revisability",
      },
      202,
    );
  };
  const result = await callTool("audit_text", {
    text: "AI policy",
    filename: "policy.md",
    profile: "insurance",
  });
  assert.equal(result.id, "job_test");
  assert.equal(result.plugin_product, "ai");
  assert.equal(requests.length, 2);
  assert.equal(requests[0].method, "GET");
  assert.equal(requests[1].method, "POST");
});

test("AI evidence-pack tool validates ZIP and uses evidence-pack mode", async () => {
  setProduct("ai");
  const directory = await mkdtemp(path.join(os.tmpdir(), "ics-plugin-"));
  const zipPath = path.join(directory, "evidence.zip");
  await writeFile(
    zipPath,
    Buffer.from([0x50, 0x4b, 0x05, 0x06, 0, 0, 0, 0]),
  );
  let uploadedMode = "";
  globalThis.fetch = async (url, options) => {
    if (String(url).endsWith("/v1/account")) {
      return jsonResponse({
        plan: "ai-founding-team",
        allowed_audit_modes: ["ai-revisability", "evidence-pack"],
      });
    }
    uploadedMode = options.headers["X-ESG-Mode"];
    return jsonResponse({ id: "job_zip", status: "queued" }, 202);
  };
  try {
    const result = await callTool("audit_evidence_pack", { path: zipPath });
    assert.equal(result.id, "job_zip");
    assert.equal(uploadedMode, "evidence-pack");
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});

test("HTML documents use the text/html upload content type", async () => {
  setProduct("esg");
  const directory = await mkdtemp(path.join(os.tmpdir(), "ics-plugin-html-"));
  const htmlPath = path.join(directory, "report.html");
  await writeFile(
    htmlPath,
    "<html><body><p>We commit to net zero by 2030.</p></body></html>",
  );
  let uploadedContentType = "";
  globalThis.fetch = async (url, options) => {
    if (String(url).endsWith("/v1/account")) {
      return jsonResponse({
        plan: "founding-team",
        allowed_audit_modes: ["commitment", "recursive-freedom"],
      });
    }
    uploadedContentType = options.headers["Content-Type"];
    return jsonResponse({ id: "job_html", status: "queued" }, 202);
  };
  try {
    const result = await callTool("audit_document", { path: htmlPath });
    assert.equal(result.id, "job_html");
    assert.equal(uploadedContentType, "text/html; charset=utf-8");
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});

test("AI Monitor sends two snapshots as a hosted JSON request", async () => {
  setProduct("ai");
  const directory = await mkdtemp(path.join(os.tmpdir(), "ics-monitor-"));
  const previousPath = path.join(directory, "policy-v1.md");
  const currentPath = path.join(directory, "policy-v2.md");
  await writeFile(
    previousPath,
    "We provide 30 days advance notice before material changes.",
  );
  await writeFile(
    currentPath,
    "We may change these terms at any time without prior notice.",
  );
  let uploaded = null;
  globalThis.fetch = async (url, options) => {
    if (String(url).endsWith("/v1/account")) {
      return jsonResponse({
        plan: "ai-professional",
        allowed_audit_modes: [
          "ai-revisability",
          "evidence-pack",
          "ai-change-monitor",
        ],
      });
    }
    uploaded = {
      mode: options.headers["X-ESG-Mode"],
      contentType: options.headers["Content-Type"],
      body: JSON.parse(String(options.body)),
    };
    return jsonResponse({ id: "job_monitor", status: "queued" }, 202);
  };
  try {
    const result = await callTool("monitor_from_snapshots", {
      previous_path: previousPath,
      current_path: currentPath,
      source_id: "provider-policy",
      source_label: "Provider Policy",
      scope: "multi_agent",
    });
    assert.equal(result.id, "job_monitor");
    assert.equal(uploaded.mode, "ai-change-monitor");
    assert.equal(uploaded.contentType, "application/json");
    assert.equal(uploaded.body.previous.filename, "policy-v1.md");
    assert.ok(uploaded.body.current.content_base64);
    assert.equal(uploaded.body.scope, "multi_agent");
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});

test("AI Exit Assurance validates ZIP and uses the exit mode", async () => {
  setProduct("ai");
  const directory = await mkdtemp(path.join(os.tmpdir(), "ics-exit-"));
  const zipPath = path.join(directory, "exit-assurance.zip");
  await writeFile(
    zipPath,
    Buffer.from([0x50, 0x4b, 0x05, 0x06, 0, 0, 0, 0]),
  );
  let uploadedMode = "";
  globalThis.fetch = async (url, options) => {
    if (String(url).endsWith("/v1/account")) {
      return jsonResponse({
        plan: "ai-assurance",
        allowed_audit_modes: [
          "ai-revisability",
          "evidence-pack",
          "ai-change-monitor",
          "ai-exit-assurance",
        ],
      });
    }
    uploadedMode = options.headers["X-ESG-Mode"];
    return jsonResponse({ id: "job_exit", status: "queued" }, 202);
  };
  try {
    const result = await callTool("audit_exit_pack", { path: zipPath });
    assert.equal(result.id, "job_exit");
    assert.equal(uploadedMode, "ai-exit-assurance");
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
});
