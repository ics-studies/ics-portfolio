import { DurableObject } from "cloudflare:workers";
import {
  activationPageFor,
  aiRevisabilityPage,
  aiRevisabilitySamplePage,
  creOsPage,
  dsEosPage,
  esgCommitmentPage,
  fcpStackPage,
  htmlResponse,
  igtSovereignPage,
  landingPage,
  memeticFirewallPage,
  privacyPage,
  synBioGuardianPage,
  termsPage,
  workspacePage,
} from "./public-pages";

const CONTAINER_PORT = 8080;
const INACTIVITY_TIMEOUT_MS = 60 * 1000;
const MAX_JSON_BODY_BYTES = 64 * 1024;
const SERVICE_VERSION = "0.7.0";
const BILLING_SYNC_CRON = "*/15 * * * *";
const RETENTION_CRON = "17 3 * * *";
const REFUND_WINDOW_DAYS = 14;
const REFUND_MAX_JOBS = 2;
const NON_RETRYABLE_CONTAINER_STATUSES = new Set([400, 413, 415, 422]);
const AUDIT_MODES = [
  "commitment",
  "recursive-freedom",
  "ai-revisability",
  "evidence-pack",
  "ai-change-monitor",
  "ai-exit-assurance",
] as const;
type AuditMode = (typeof AUDIT_MODES)[number];
const REVIEW_PROFILES = [
  "general",
  "news_media",
  "advertising",
  "insurance",
  "industrial_design",
] as const;
type ReviewProfile = (typeof REVIEW_PROFILES)[number];
const GOVERNANCE_SCOPES = [
  "single_system",
  "vendor_portfolio",
  "multi_agent",
] as const;
type GovernanceScope = (typeof GOVERNANCE_SCOPES)[number];
const PLAN_LIMITS = {
  trial: 5,
  starter: 25,
  "founding-team": 100,
  "ai-founding-team": 100,
  "ai-professional": 300,
  "ai-assurance": 600,
  pro: 150,
  enterprise: 10_000,
} as const;
type Plan = keyof typeof PLAN_LIMITS;
type ProductKey = "esg" | "ai";

const PLAN_CAPABILITIES = {
  trial: ["review"],
  starter: ["review"],
  "founding-team": ["review"],
  "ai-founding-team": ["review"],
  "ai-professional": ["review", "monitor"],
  "ai-assurance": ["review", "monitor", "exit_assurance"],
  pro: ["review"],
  enterprise: ["review", "monitor", "exit_assurance"],
} as const;
type Capability = "review" | "monitor" | "exit_assurance";
const MODE_CAPABILITIES: Record<AuditMode, Capability> = {
  commitment: "review",
  "recursive-freedom": "review",
  "ai-revisability": "review",
  "evidence-pack": "review",
  "ai-change-monitor": "monitor",
  "ai-exit-assurance": "exit_assurance",
};
const PLAN_MONITOR_SOURCE_LIMITS = {
  trial: 0,
  starter: 0,
  "founding-team": 0,
  "ai-founding-team": 0,
  "ai-professional": 50,
  "ai-assurance": 150,
  pro: 0,
  enterprise: 1000,
} as const;
const PLAN_EXIT_ASSESSMENT_LIMITS = {
  trial: 0,
  starter: 0,
  "founding-team": 0,
  "ai-founding-team": 0,
  "ai-professional": 0,
  "ai-assurance": 5,
  pro: 0,
  enterprise: 100,
} as const;
const PLAN_MODES = {
  trial: ["commitment", "recursive-freedom"],
  starter: ["commitment", "recursive-freedom"],
  "founding-team": ["commitment", "recursive-freedom"],
  "ai-founding-team": ["ai-revisability", "evidence-pack"],
  "ai-professional": [
    "ai-revisability",
    "evidence-pack",
    "ai-change-monitor",
  ],
  "ai-assurance": [
    "ai-revisability",
    "evidence-pack",
    "ai-change-monitor",
    "ai-exit-assurance",
  ],
  pro: ["commitment", "recursive-freedom"],
  enterprise: [
    "commitment",
    "recursive-freedom",
    "ai-revisability",
    "evidence-pack",
    "ai-change-monitor",
    "ai-exit-assurance",
  ],
} as const;

interface Organization {
  id: string;
  name: string;
  plan: Plan;
  monthly_document_limit: number;
  documents_used: number;
  usage_period: string;
  active: number;
  billing_provider?: string | null;
  billing_external_id?: string | null;
  billing_product_id?: string | null;
  billing_status?: string | null;
  billing_last_checked_at?: string | null;
  billing_started_at?: string | null;
  gumroad_license_hash?: string | null;
  gumroad_license_ciphertext?: string | null;
  gumroad_license_iv?: string | null;
}

interface AuditJob {
  id: string;
  organization_id: string;
  status: string;
  filename: string;
  content_type: string;
  byte_count: number;
  upload_key: string;
  report_key: string | null;
  weights: string;
  audit_mode: AuditMode;
  audit_profile: ReviewProfile;
  audit_scope: GovernanceScope;
  error: string | null;
  attempts: number;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

interface QueueJob {
  job_id: string;
}

const jsonHeaders = {
  "content-type": "application/json; charset=utf-8",
  "cache-control": "no-store",
  "x-content-type-options": "nosniff",
  "referrer-policy": "no-referrer",
};

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: jsonHeaders,
  });
}

function nowIso(): string {
  return new Date().toISOString();
}

function currentPeriod(): string {
  return new Date().toISOString().slice(0, 7);
}

function cleanFilename(
  raw: string | null,
  allowZip = false,
  allowJson = false,
): string | null {
  if (!raw) return null;
  let decoded: string;
  try {
    decoded = decodeURIComponent(raw);
  } catch {
    return null;
  }
  const filename = decoded.split(/[\\/]/).pop()?.trim() ?? "";
  if (
    !filename ||
    filename.length > 180 ||
    /[\u0000-\u001f\u007f]/.test(filename) ||
    !(allowZip
      ? /\.zip$/i.test(filename)
      : allowJson
        ? /\.json$/i.test(filename)
        : /\.(pdf|docx|txt|md|markdown|html|htm)$/i.test(filename))
  ) {
    return null;
  }
  return filename;
}

function cleanAuditMode(raw: string | null): AuditMode | null {
  const value = (raw ?? "commitment").trim().toLowerCase();
  return AUDIT_MODES.includes(value as AuditMode) ? (value as AuditMode) : null;
}

function cleanReviewProfile(raw: string | null): ReviewProfile | null {
  const value = (raw ?? "general").trim().toLowerCase();
  return REVIEW_PROFILES.includes(value as ReviewProfile)
    ? (value as ReviewProfile)
    : null;
}

function cleanGovernanceScope(raw: string | null): GovernanceScope | null {
  const value = (raw ?? "single_system").trim().toLowerCase();
  return GOVERNANCE_SCOPES.includes(value as GovernanceScope)
    ? (value as GovernanceScope)
    : null;
}

function cleanProductKey(raw: unknown): ProductKey | null {
  if (raw == null || raw === "") return "esg";
  return raw === "ai" || raw === "esg" ? raw : null;
}

function productPlan(product: ProductKey): Plan {
  return product === "ai" ? "ai-founding-team" : "founding-team";
}

function productApiPrefix(product: ProductKey): string {
  return product === "ai" ? "ai_live_" : "esg_live_";
}

function productGumroadId(env: Env, product: ProductKey): string {
  return (
    (product === "ai" ? env.GUMROAD_AI_PRODUCT_ID : env.GUMROAD_PRODUCT_ID) ?? ""
  );
}

function isAIPlan(plan: Plan): boolean {
  return plan.startsWith("ai-");
}

function billingProduct(
  env: Env,
  plan: Plan,
  billingProductId: string | null,
): ProductKey | null {
  if (billingProductId && billingProductId === env.GUMROAD_AI_PRODUCT_ID) {
    return "ai";
  }
  if (billingProductId && billingProductId === env.GUMROAD_PRODUCT_ID) {
    return "esg";
  }
  if (isAIPlan(plan)) return "ai";
  return plan === "enterprise" ? null : "esg";
}

function planAllowsMode(plan: Plan, mode: AuditMode): boolean {
  return (PLAN_MODES[plan] as readonly AuditMode[]).includes(mode);
}

function allowedModesForPlan(plan: Plan): AuditMode[] {
  return AUDIT_MODES.filter((mode) => planAllowsMode(plan, mode));
}

function allowedCapabilitiesForPlan(plan: Plan): Capability[] {
  return [...PLAN_CAPABILITIES[plan]];
}

function bytesToHex(bytes: Uint8Array): string {
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function bytesToBase64Url(bytes: Uint8Array): string {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/g, "");
}

async function sha256Hex(value: string): Promise<string> {
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(value),
  );
  return bytesToHex(new Uint8Array(digest));
}

function textToBase64Url(value: string): string {
  return bytesToBase64Url(new TextEncoder().encode(value));
}

async function hmacHex(secret: string, value: string): Promise<string> {
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signature = await crypto.subtle.sign(
    "HMAC",
    key,
    new TextEncoder().encode(value),
  );
  return bytesToHex(new Uint8Array(signature));
}

async function timingSafeEqual(left: string, right: string): Promise<boolean> {
  const leftHash = new Uint8Array(
    await crypto.subtle.digest("SHA-256", new TextEncoder().encode(left)),
  );
  const rightHash = new Uint8Array(
    await crypto.subtle.digest("SHA-256", new TextEncoder().encode(right)),
  );
  let difference = 0;
  for (let index = 0; index < leftHash.length; index += 1) {
    difference |= leftHash[index] ^ rightHash[index];
  }
  return difference === 0;
}

function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
}

function base64ToBytes(value: string): Uint8Array {
  const binary = atob(value.replace(/\s/g, ""));
  return Uint8Array.from(binary, (character) => character.charCodeAt(0));
}

async function importGumroadEncryptionKey(secret: string): Promise<CryptoKey> {
  const raw = base64ToBytes(secret);
  if (raw.byteLength !== 32) {
    throw new Error("ESG_GUMROAD_ENCRYPTION_KEY must decode to 32 bytes");
  }
  return crypto.subtle.importKey("raw", raw, "AES-GCM", false, [
    "encrypt",
    "decrypt",
  ]);
}

async function encryptGumroadLicense(
  licenseKey: string,
  secret: string,
): Promise<{ ciphertext: string; iv: string }> {
  const key = await importGumroadEncryptionKey(secret);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const encrypted = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    key,
    new TextEncoder().encode(licenseKey),
  );
  return {
    ciphertext: bytesToBase64(new Uint8Array(encrypted)),
    iv: bytesToBase64(iv),
  };
}

async function decryptGumroadLicense(
  ciphertext: string,
  iv: string,
  secret: string,
): Promise<string> {
  const key = await importGumroadEncryptionKey(secret);
  const decrypted = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: base64ToBytes(iv) },
    key,
    base64ToBytes(ciphertext),
  );
  return new TextDecoder().decode(decrypted);
}

interface GumroadLicenseResult {
  state: "active" | "inactive" | "unknown";
  status: string;
  saleId?: string;
  cancellationScheduled?: boolean;
}

function gumroadTimestampEnded(value: unknown): boolean {
  if (typeof value !== "string" || !value) return false;
  const timestamp = Date.parse(value);
  return Number.isFinite(timestamp) && timestamp <= Date.now();
}

async function verifyGumroadLicense(
  env: Env,
  licenseKey: string,
  productId: string,
): Promise<GumroadLicenseResult> {
  if (!productId) {
    return { state: "unknown", status: "not_configured" };
  }
  const form = new URLSearchParams({
    product_id: productId,
    license_key: licenseKey,
    increment_uses_count: "false",
  });
  let response: Response;
  try {
    response = await fetch(
      `${env.GUMROAD_API_URL.replace(/\/+$/, "")}/v2/licenses/verify`,
      {
        method: "POST",
        headers: {
          "content-type": "application/x-www-form-urlencoded",
          "user-agent": `esg-commitment-audit/${SERVICE_VERSION}`,
        },
        body: form,
        signal: AbortSignal.timeout(20_000),
      },
    );
  } catch {
    return { state: "unknown", status: "verification_unavailable" };
  }

  let result: Record<string, unknown> = {};
  try {
    result = (await response.json()) as Record<string, unknown>;
  } catch {
    if (response.status === 404 || response.status === 422) {
      return { state: "inactive", status: "invalid_license" };
    }
    return { state: "unknown", status: "invalid_response" };
  }
  if (response.status === 404 || response.status === 422 || result.success !== true) {
    return { state: "inactive", status: "invalid_license" };
  }
  if (!response.ok) {
    return { state: "unknown", status: "verification_unavailable" };
  }
  const purchase =
    typeof result.purchase === "object" && result.purchase
      ? (result.purchase as Record<string, unknown>)
      : null;
  if (!purchase) return { state: "inactive", status: "purchase_missing" };
  if (purchase.refunded === true) {
    return { state: "inactive", status: "refunded" };
  }
  if (purchase.disputed === true || purchase.chargebacked === true) {
    return { state: "inactive", status: "disputed" };
  }
  if (gumroadTimestampEnded(purchase.subscription_failed_at)) {
    return { state: "inactive", status: "payment_failed" };
  }
  if (gumroadTimestampEnded(purchase.subscription_ended_at)) {
    return { state: "inactive", status: "ended" };
  }
  const cancellationScheduled =
    typeof purchase.subscription_cancelled_at === "string" &&
    purchase.subscription_cancelled_at.length > 0;
  return {
    state: "active",
    status: cancellationScheduled ? "cancellation_scheduled" : "active",
    saleId: typeof purchase.sale_id === "string" ? purchase.sale_id : undefined,
    cancellationScheduled,
  };
}

async function syncGumroadBilling(env: Env): Promise<void> {
  const secret = env.ESG_GUMROAD_ENCRYPTION_KEY;
  if (!secret) return;
  const rows = await env.DB.prepare(
    `SELECT id, plan, active, billing_product_id,
            gumroad_license_ciphertext, gumroad_license_iv
       FROM organizations
      WHERE billing_provider = 'gumroad'
        AND gumroad_license_ciphertext IS NOT NULL
        AND gumroad_license_iv IS NOT NULL
      ORDER BY COALESCE(billing_last_checked_at, '') ASC
      LIMIT 20`,
  ).all<{
    id: string;
    plan: Plan;
    active: number;
    billing_product_id: string | null;
    gumroad_license_ciphertext: string;
    gumroad_license_iv: string;
  }>();

  for (const row of rows.results) {
    try {
      const licenseKey = await decryptGumroadLicense(
        row.gumroad_license_ciphertext,
        row.gumroad_license_iv,
        secret,
      );
      const product = billingProduct(env, row.plan, row.billing_product_id);
      if (!product) {
        console.error("gumroad_billing_product_unresolved", {
          organization_id: row.id,
          plan: row.plan,
        });
        await env.DB.prepare(
          "UPDATE organizations SET billing_last_checked_at = ? WHERE id = ?",
        )
          .bind(nowIso(), row.id)
          .run();
        continue;
      }
      const productId = row.billing_product_id || productGumroadId(env, product);
      const verification = await verifyGumroadLicense(
        env,
        licenseKey,
        productId,
      );
      const checkedAt = nowIso();
      if (verification.state === "unknown") {
        await env.DB.prepare(
          "UPDATE organizations SET billing_last_checked_at = ? WHERE id = ?",
        )
          .bind(checkedAt, row.id)
          .run();
        continue;
      }
      await env.DB.prepare(
        `UPDATE organizations
            SET billing_status = ?, billing_last_checked_at = ?, active = ?,
                billing_started_at = COALESCE(billing_started_at, created_at)
          WHERE id = ?`,
      )
        .bind(
          verification.status,
          checkedAt,
          verification.state === "active" ? 1 : 0,
          row.id,
        )
        .run();
    } catch (error) {
      console.error("gumroad_billing_sync_failed", {
        organization_id: row.id,
        error: error instanceof Error ? error.message : String(error),
      });
    }
  }
}

async function authenticate(request: Request, env: Env): Promise<Organization | null> {
  const authorization = request.headers.get("authorization") ?? "";
  const match = /^Bearer\s+(.+)$/i.exec(authorization);
  if (!match) return null;
  const keyHash = await sha256Hex(match[1]);
  return env.DB.prepare(
    `SELECT o.*
       FROM api_keys AS k
       JOIN organizations AS o ON o.id = k.organization_id
      WHERE k.key_hash = ? AND k.revoked_at IS NULL AND o.active = 1`,
  )
    .bind(keyHash)
    .first<Organization>();
}

async function requireAdmin(request: Request, env: Env): Promise<boolean> {
  const supplied = request.headers.get("x-esg-admin-token") ?? "";
  return (
    Boolean(env.ESG_ADMIN_TOKEN) &&
    Boolean(supplied) &&
    (await timingSafeEqual(supplied, env.ESG_ADMIN_TOKEN))
  );
}

function refundWindowEndsAt(startedAt: string): string | null {
  const parsed = Date.parse(startedAt);
  if (!Number.isFinite(parsed)) return null;
  return new Date(parsed + REFUND_WINDOW_DAYS * 24 * 60 * 60 * 1000).toISOString();
}

function refundEligibilityPayload(
  organization: Organization,
  counts: {
    consumed_jobs: number;
    completed_jobs: number;
    evidence_pack_jobs: number;
  },
): Record<string, unknown> {
  const startedAt = organization.billing_started_at ?? null;
  const windowEndsAt = startedAt ? refundWindowEndsAt(startedAt) : null;
  const withinWindow =
    windowEndsAt !== null && Date.now() <= Date.parse(windowEndsAt);
  const reasons: string[] = [];
  if (organization.billing_provider !== "gumroad") {
    reasons.push("not_a_gumroad_subscription");
  }
  if (!startedAt || !Number.isFinite(Date.parse(startedAt))) {
    reasons.push("billing_start_date_missing");
  } else if (!withinWindow) {
    reasons.push("refund_window_expired");
  }
  if (counts.consumed_jobs > REFUND_MAX_JOBS) {
    reasons.push("refund_job_limit_exceeded");
  }
  if (counts.evidence_pack_jobs > 0) {
    reasons.push("evidence_pack_processing_started");
  }
  const eligible = reasons.length === 0;
  return {
    organization_id: organization.id,
    organization_name: organization.name,
    plan: organization.plan,
    billing_provider: organization.billing_provider ?? null,
    billing_status: organization.billing_status ?? null,
    billing_started_at: startedAt,
    refund_window_days: REFUND_WINDOW_DAYS,
    refund_window_ends_at: windowEndsAt,
    within_refund_window: withinWindow,
    max_refundable_jobs: REFUND_MAX_JOBS,
    completed_jobs: counts.completed_jobs,
    consumed_jobs: counts.consumed_jobs,
    evidence_pack_jobs: counts.evidence_pack_jobs,
    eligible,
    recommendation: eligible ? "approve_refund" : "manual_review_or_decline",
    reasons,
    policy: "fair-use-first-purchase-14-days-v1",
  };
}

async function reserveJob(
  env: Env,
  organizationId: string,
  jobId: string,
  filename: string,
  contentType: string,
  byteCount: number,
  uploadKey: string,
  weights: string,
  auditMode: AuditMode,
  auditProfile: ReviewProfile,
  auditScope: GovernanceScope,
): Promise<boolean> {
  const period = currentPeriod();
  const createdAt = nowIso();
  const results = await env.DB.batch([
    env.DB.prepare(
      `UPDATE organizations
          SET documents_used = CASE
                WHEN usage_period = ? THEN documents_used + 1
                ELSE 1
              END,
              usage_period = ?
        WHERE id = ?
          AND active = 1
          AND CASE
                WHEN usage_period = ? THEN documents_used < monthly_document_limit
                ELSE 1
              END`,
    ).bind(period, period, organizationId, period),
    env.DB.prepare(
      `INSERT INTO audit_jobs
        (id, organization_id, status, filename, content_type, byte_count,
         upload_key, weights, audit_mode, audit_profile, audit_scope, created_at)
       SELECT ?, ?, 'queued', ?, ?, ?, ?, ?, ?, ?, ?, ?
        WHERE changes() = 1`,
    ).bind(
      jobId,
      organizationId,
      filename,
      contentType,
      byteCount,
      uploadKey,
      weights,
      auditMode,
      auditProfile,
      auditScope,
      createdAt,
    ),
  ]);
  return (
    Number(results[0]?.meta.changes ?? 0) === 1 &&
    Number(results[1]?.meta.changes ?? 0) === 1
  );
}

async function refundReservation(
  env: Env,
  jobId: string,
  message: string,
): Promise<void> {
  await env.DB.batch([
    env.DB.prepare(
      `UPDATE audit_jobs
          SET status = 'failed', error = ?, completed_at = ?
        WHERE id = ? AND status IN ('queued', 'running')`,
    ).bind(message.slice(0, 2000), nowIso(), jobId),
    env.DB.prepare(
      `UPDATE organizations
          SET documents_used = MAX(0, documents_used - 1)
        WHERE id = (SELECT organization_id FROM audit_jobs WHERE id = ?)
          AND changes() = 1`,
    ).bind(jobId),
  ]);
}

function jobPayload(job: AuditJob): Record<string, unknown> {
  return {
    id: job.id,
    status: job.status,
    filename: job.filename,
    byte_count: job.byte_count,
    weights: job.weights,
    audit_mode: job.audit_mode,
    audit_profile: job.audit_profile,
    audit_scope: job.audit_scope,
    error: job.error,
    attempts: job.attempts,
    created_at: job.created_at,
    started_at: job.started_at,
    completed_at: job.completed_at,
  };
}

async function callContainer(
  env: Env,
  job: AuditJob,
  body: ReadableStream,
): Promise<Response> {
  if (!env.ESG_INTERNAL_TOKEN?.trim()) {
    throw new Error("ESG_INTERNAL_TOKEN is not configured");
  }
  const container = env.AUDIT_CONTAINER.getByName(job.id);
  const modeEndpoints: Partial<Record<AuditMode, string>> = {
    "evidence-pack": "/evidence-pack",
    "ai-change-monitor": "/change-monitor",
    "ai-exit-assurance": "/exit-assurance",
  };
  const endpoint = modeEndpoints[job.audit_mode] ?? "/audit";
  return container.fetch(
    new Request(`http://container${endpoint}`, {
      method: "POST",
      headers: {
        "content-type": job.content_type,
        "x-esg-filename": encodeURIComponent(job.filename),
        "x-esg-max-pages": env.MAX_DOCUMENT_PAGES,
        "x-esg-weights": job.weights,
        "x-esg-mode": job.audit_mode,
        "x-esg-profile": job.audit_profile,
        "x-esg-scope": job.audit_scope,
        "x-esg-internal-token": env.ESG_INTERNAL_TOKEN,
      },
      body,
    }),
  );
}

async function processQueueMessage(
  message: Message<QueueJob>,
  env: Env,
): Promise<void> {
  const jobId = message.body.job_id;
  const job = await env.DB.prepare("SELECT * FROM audit_jobs WHERE id = ?")
    .bind(jobId)
    .first<AuditJob>();
  if (!job || ["completed", "failed", "cancelled"].includes(job.status)) {
    message.ack();
    return;
  }
  await env.DB.prepare(
    `UPDATE audit_jobs
        SET status = 'running', started_at = COALESCE(started_at, ?),
            attempts = attempts + 1, error = NULL
      WHERE id = ?`,
  )
    .bind(nowIso(), jobId)
    .run();
  const upload = await env.REPORTS.get(job.upload_key);
  if (!upload?.body) {
    if (message.attempts >= 3) {
      await refundReservation(env, jobId, "Uploaded source file was not found");
    } else {
      await env.DB.prepare(
        "UPDATE audit_jobs SET status = 'queued', error = ? WHERE id = ?",
      )
        .bind("Uploaded source file was not found", jobId)
        .run();
    }
    message.retry({ delaySeconds: Math.min(120, 30 * message.attempts) });
    return;
  }
  try {
    const response = await callContainer(env, job, upload.body);
    if (!response.ok) {
      const detail = (await response.text()).slice(0, 1000);
      if (NON_RETRYABLE_CONTAINER_STATUSES.has(response.status)) {
        await refundReservation(
          env,
          jobId,
          `Container returned ${response.status}: ${detail}`,
        );
        await env.REPORTS.delete(job.upload_key);
        message.ack();
        return;
      }
      throw new Error(`Container returned ${response.status}: ${detail}`);
    }
    const reportBody = await response.text();
    JSON.parse(reportBody);
    const reportKey = `orgs/${job.organization_id}/reports/${job.id}.json`;
    await env.REPORTS.put(reportKey, reportBody, {
      httpMetadata: { contentType: "application/json; charset=utf-8" },
      customMetadata: { organization_id: job.organization_id, job_id: job.id },
    });
    await env.DB.prepare(
      `UPDATE audit_jobs
          SET status = 'completed', report_key = ?, completed_at = ?, error = NULL
        WHERE id = ?`,
    )
      .bind(reportKey, nowIso(), jobId)
      .run();
    await env.REPORTS.delete(job.upload_key);
    message.ack();
  } catch (error) {
    const detail = error instanceof Error ? error.message : String(error);
    if (message.attempts >= 3) {
      await refundReservation(env, jobId, detail);
      await env.REPORTS.delete(job.upload_key);
    } else {
      await env.DB.prepare(
        "UPDATE audit_jobs SET status = 'queued', error = ? WHERE id = ?",
      )
        .bind(detail.slice(0, 2000), jobId)
        .run();
    }
    message.retry({ delaySeconds: Math.min(120, 30 * message.attempts) });
  }
}

function parseStripeSignature(header: string): {
  timestamp: string;
  signatures: string[];
} {
  const values = new Map<string, string[]>();
  for (const part of header.split(",")) {
    const [key, ...rest] = part.split("=");
    if (!key || rest.length === 0) continue;
    values.set(key, [...(values.get(key) ?? []), rest.join("=")]);
  }
  return {
    timestamp: values.get("t")?.[0] ?? "",
    signatures: values.get("v1") ?? [],
  };
}

async function verifyStripe(
  request: Request,
  body: string,
  secret: string,
): Promise<{ valid: boolean; event: Record<string, unknown> | null }> {
  const { timestamp, signatures } = parseStripeSignature(
    request.headers.get("stripe-signature") ?? "",
  );
  if (!timestamp || !/^\d+$/.test(timestamp)) return { valid: false, event: null };
  if (Math.abs(Math.floor(Date.now() / 1000) - Number(timestamp)) > 300) {
    return { valid: false, event: null };
  }
  const expected = await hmacHex(secret, `${timestamp}.${body}`);
  const valid = await Promise.all(
    signatures.map((signature) => timingSafeEqual(signature, expected)),
  ).then((matches) => matches.some(Boolean));
  if (!valid) return { valid: false, event: null };
  try {
    return { valid: true, event: JSON.parse(body) as Record<string, unknown> };
  } catch {
    return { valid: true, event: null };
  }
}

async function verifyGenericWebhook(
  request: Request,
  body: string,
  secret: string,
): Promise<boolean> {
  const timestamp = request.headers.get("x-esg-timestamp") ?? "";
  const signature = (request.headers.get("x-esg-signature") ?? "").replace(
    /^sha256=/,
    "",
  );
  if (!timestamp || !/^\d+$/.test(timestamp)) return false;
  if (Math.abs(Math.floor(Date.now() / 1000) - Number(timestamp)) > 300) {
    return false;
  }
  const expected = await hmacHex(secret, `${timestamp}.${body}`);
  return timingSafeEqual(signature, expected);
}

function sanitizePlan(value: unknown): Plan | null {
  return typeof value === "string" && value in PLAN_LIMITS ? (value as Plan) : null;
}

export class AuditContainer extends DurableObject<Env> {
  private starting: Promise<void> | undefined;

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    if (ctx.container?.running) {
      void ctx.blockConcurrencyWhile(() =>
        ctx.container!.setInactivityTimeout(INACTIVITY_TIMEOUT_MS),
      );
    }
  }

  override async fetch(request: Request): Promise<Response> {
    this.starting ??= this.startAndWaitForPort().finally(() => {
      this.starting = undefined;
    });
    await this.starting;
    const url = new URL(request.url);
    url.protocol = "http:";
    url.host = "container";
    const forwarded = new Request(url, request);
    forwarded.headers.delete("host");
    return this.ctx.container!.getTcpPort(CONTAINER_PORT).fetch(forwarded);
  }

  async stopContainer(): Promise<boolean> {
    if (!this.ctx.container?.running) return false;
    await this.ctx.container.destroy("Stopped by ICS audit lifecycle control");
    return true;
  }

  private async startAndWaitForPort(): Promise<void> {
    const container = this.ctx.container;
    if (!container) throw new Error("Container binding is unavailable");
    if (!container.running) {
      container.start({
        enableInternet: false,
        env: { ESG_INTERNAL_TOKEN: this.env.ESG_INTERNAL_TOKEN },
      });
    }
    await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);
    const port = container.getTcpPort(CONTAINER_PORT);
    for (let attempt = 0; attempt < 100; attempt += 1) {
      try {
        const response = await port.fetch("http://container/health", {
          signal: AbortSignal.timeout(1000),
        });
        await response.body?.cancel();
        if (response.ok) return;
      } catch {
        // The port may not yet be listening while the image starts.
      }
      await scheduler.wait(200);
    }
    throw new Error("Container did not become ready on port 8080");
  }

}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";
    if (request.method === "GET" && path === "/") {
      return htmlResponse(landingPage);
    }
    if (request.method === "GET" && path === "/esg-commitment-audit") {
      return htmlResponse(esgCommitmentPage);
    }
    if (request.method === "GET" && path === "/cre-os") {
      return htmlResponse(creOsPage);
    }
    if (request.method === "GET" && path === "/ds-eos") {
      return htmlResponse(dsEosPage);
    }
    if (request.method === "GET" && path === "/fcp-stack") {
      return htmlResponse(fcpStackPage);
    }
    if (request.method === "GET" && path === "/igt-sovereign") {
      return htmlResponse(igtSovereignPage);
    }
    if (request.method === "GET" && path === "/synbio-guardian") {
      return htmlResponse(synBioGuardianPage);
    }
    if (request.method === "GET" && path === "/memetic-firewall") {
      return htmlResponse(memeticFirewallPage);
    }
    if (request.method === "GET" && path === "/privacy") {
      return htmlResponse(privacyPage);
    }
    if (request.method === "GET" && path === "/terms") {
      return htmlResponse(termsPage);
    }
    if (request.method === "GET" && path === "/activate") {
      return htmlResponse(activationPageFor("esg"), 200, {
        allowInlineScript: true,
      });
    }
    if (
      request.method === "GET" &&
      path === "/ai-revisability-audit/activate"
    ) {
      return htmlResponse(activationPageFor("ai"), 200, {
        allowInlineScript: true,
      });
    }
    if (request.method === "GET" && path === "/workspace") {
      return htmlResponse(workspacePage, 200, { allowInlineScript: true });
    }
    if (request.method === "GET" && path === "/ai-revisability-audit") {
      return htmlResponse(aiRevisabilityPage);
    }
    if (request.method === "GET" && path === "/ai-revisability-audit/sample") {
      return htmlResponse(aiRevisabilitySamplePage);
    }
    if (request.method === "GET" && path === "/recursive-freedom") {
      return Response.redirect(
        new URL("/ai-revisability-audit", request.url).toString(),
        308,
      );
    }
    if (request.method === "GET" && path === "/recursive-freedom/sample") {
      return Response.redirect(
        new URL("/ai-revisability-audit/sample", request.url).toString(),
        308,
      );
    }
    if (path === "/v1/health" && request.method === "GET") {
      await env.DB.prepare("SELECT 1").first();
      return json({
        status: "ok",
        service: env.SERVICE_NAME,
        version: SERVICE_VERSION,
        region: request.cf?.colo,
      });
    }
    if (path === "/v1/offers" && request.method === "GET") {
      const publicUrl = env.PUBLIC_BASE_URL.replace(/\/+$/, "");
      return json({
        currency: "USD",
        interval: "month",
        refund_days: REFUND_WINDOW_DAYS,
        refund_max_consumed_jobs: REFUND_MAX_JOBS,
        refund_policy:
          "Full refund on the first purchase within 14 days if no more than two non-failed audit jobs have been accepted and no evidence, Monitor or Exit Assurance review has started.",
        refund_policy_url: `${publicUrl}/terms#refunds`,
        free_evaluation:
          "Local CLI and local web workflows are available for evaluation before purchase.",
        support_email: "members@ics-studies.org",
        offers: [
          {
            product: "ai",
            name: "AI Alignment Revisability Audit — Founding Team",
            plan: "ai-founding-team",
            price_monthly: 99,
            monthly_jobs: PLAN_LIMITS["ai-founding-team"],
            organization_limit: 20,
            api_key_prefix: "ai_live_",
            checkout_url:
              "https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit",
            activation_url: `${publicUrl}/ai-revisability-audit/activate`,
            product_url: `${publicUrl}/ai-revisability-audit`,
            capabilities: ["review"],
            allowed_modes: PLAN_MODES["ai-founding-team"],
            governance_scopes: GOVERNANCE_SCOPES,
            multi_agent_module: true,
            approved_upgrade_plans: [
              {
                plan: "ai-professional",
                price_monthly: 249,
                capabilities: ["review", "monitor"],
                status: "pending_checkout",
              },
              {
                plan: "ai-assurance",
                price_monthly: 499,
                capabilities: ["review", "monitor", "exit_assurance"],
                status: "pending_checkout",
              },
              {
                plan: "enterprise",
                price_monthly: 1500,
                capabilities: ["review", "monitor", "exit_assurance"],
                status: "contact_sales",
              },
            ],
            privacy_url: `${publicUrl}/privacy`,
            terms_url: `${publicUrl}/terms`,
          },
          {
            product: "esg",
            name: "ESG Commitment Audit — Founding Small Team",
            plan: "founding-team",
            price_monthly: 29,
            monthly_jobs: PLAN_LIMITS["founding-team"],
            organization_limit: 20,
            api_key_prefix: "esg_live_",
            checkout_url:
              "https://icsstudies.gumroad.com/l/esg-commitment-audit",
            activation_url: `${publicUrl}/activate`,
            product_url: `${publicUrl}/esg-commitment-audit`,
            privacy_url: `${publicUrl}/privacy`,
            terms_url: `${publicUrl}/terms`,
          },
        ],
      });
    }
    if (path === "/v1/admin/organizations" && request.method === "POST") {
      if (!(await requireAdmin(request, env))) {
        return json({ error: "Admin authorization required" }, 401);
      }
      const contentLength = Number(request.headers.get("content-length") ?? "0");
      if (contentLength > MAX_JSON_BODY_BYTES) {
        return json({ error: "Admin payload is too large" }, 413);
      }
      let payload: Record<string, unknown>;
      try {
        payload = (await request.json()) as Record<string, unknown>;
      } catch {
        return json({ error: "Invalid JSON" }, 400);
      }
      const name = typeof payload.name === "string" ? payload.name.trim() : "";
      const plan = sanitizePlan(payload.plan ?? "trial");
      if (!name || name.length > 160 || !plan) {
        return json({ error: "name and valid plan are required" }, 400);
      }
      const organizationId = `org_${crypto.randomUUID().replaceAll("-", "")}`;
      const keyId = `key_${crypto.randomUUID().replaceAll("-", "")}`;
      const tokenBytes = crypto.getRandomValues(new Uint8Array(32));
      const apiKey = `${productApiPrefix(isAIPlan(plan) ? "ai" : "esg")}${bytesToBase64Url(tokenBytes)}`;
      const keyHash = await sha256Hex(apiKey);
      const createdAt = nowIso();
      await env.DB.batch([
        env.DB.prepare(
          `INSERT INTO organizations
            (id, name, plan, monthly_document_limit, documents_used,
             usage_period, active, created_at, billing_started_at)
           VALUES (?, ?, ?, ?, 0, ?, 1, ?, ?)`,
        ).bind(
          organizationId,
          name,
          plan,
          PLAN_LIMITS[plan],
          currentPeriod(),
          createdAt,
          plan === "trial" ? null : createdAt,
        ),
        env.DB.prepare(
          `INSERT INTO api_keys
            (id, organization_id, name, key_hash, prefix, created_at)
           VALUES (?, ?, 'initial', ?, ?, ?)`,
        ).bind(keyId, organizationId, keyHash, apiKey.slice(0, 16), createdAt),
      ]);
      return json(
        {
          organization_id: organizationId,
          plan,
          monthly_document_limit: PLAN_LIMITS[plan],
          api_key_id: keyId,
          api_key: apiKey,
        },
        201,
      );
    }

    const adminStopMatch = /^\/v1\/admin\/audits\/([^/]+)\/stop$/.exec(path);
    if (adminStopMatch && request.method === "POST") {
      if (!(await requireAdmin(request, env))) {
        return json({ error: "Admin authorization required" }, 401);
      }
      const container = env.AUDIT_CONTAINER.getByName(
        adminStopMatch[1],
      ) as DurableObjectStub<AuditContainer>;
      const stopped = await container.stopContainer();
      return json({ stopped });
    }

    const adminRefundMatch =
      /^\/v1\/admin\/organizations\/([^/]+)\/refund-eligibility$/.exec(path);
    if (adminRefundMatch && request.method === "GET") {
      if (!(await requireAdmin(request, env))) {
        return json({ error: "Admin authorization required" }, 401);
      }
      const organizationId = adminRefundMatch[1];
      const organization = await env.DB.prepare(
        `SELECT id, name, plan, active, created_at, billing_provider,
                billing_status, billing_started_at
           FROM organizations
          WHERE id = ?`,
      )
        .bind(organizationId)
        .first<Organization>();
      if (!organization) {
        return json({ error: "Organization not found" }, 404);
      }
      const startedAt = organization.billing_started_at ?? null;
      const counts = await env.DB.prepare(
        `SELECT
           COALESCE(SUM(CASE WHEN status <> 'failed' THEN 1 ELSE 0 END), 0)
             AS consumed_jobs,
           COALESCE(SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END), 0)
             AS completed_jobs,
           COALESCE(SUM(
             CASE
               WHEN audit_mode IN (
                 'evidence-pack', 'ai-change-monitor', 'ai-exit-assurance'
               ) AND status <> 'failed' THEN 1
               ELSE 0
             END
           ), 0) AS evidence_pack_jobs
         FROM audit_jobs
         WHERE organization_id = ?
           AND (? IS NULL OR created_at >= ?)`,
      )
        .bind(organizationId, startedAt, startedAt)
        .first<{
          consumed_jobs: number;
          completed_jobs: number;
          evidence_pack_jobs: number;
        }>();
      return json(
        refundEligibilityPayload(organization, {
          consumed_jobs: Number(counts?.consumed_jobs ?? 0),
          completed_jobs: Number(counts?.completed_jobs ?? 0),
          evidence_pack_jobs: Number(counts?.evidence_pack_jobs ?? 0),
        }),
      );
    }

    const adminDeactivateMatch =
      /^\/v1\/admin\/organizations\/([^/]+)\/deactivate$/.exec(path);
    if (adminDeactivateMatch && request.method === "POST") {
      if (!(await requireAdmin(request, env))) {
        return json({ error: "Admin authorization required" }, 401);
      }
      const contentLength = Number(request.headers.get("content-length") ?? "0");
      if (contentLength > MAX_JSON_BODY_BYTES) {
        return json({ error: "Admin payload is too large" }, 413);
      }
      let payload: Record<string, unknown> = {};
      if (contentLength > 0) {
        try {
          payload = (await request.json()) as Record<string, unknown>;
        } catch {
          return json({ error: "Invalid JSON" }, 400);
        }
      }
      const requestedReason =
        typeof payload.reason === "string" ? payload.reason.trim() : "";
      const reason =
        requestedReason === "refund" ? "refund_approved" : "manually_deactivated";
      const organizationId = adminDeactivateMatch[1];
      const updated = await env.DB.prepare(
        `UPDATE organizations
            SET active = 0, billing_status = ?
          WHERE id = ?`,
      )
        .bind(reason, organizationId)
        .run();
      if (Number(updated.meta.changes ?? 0) === 0) {
        return json({ error: "Organization not found" }, 404);
      }
      return json({
        organization_id: organizationId,
        active: false,
        billing_status: reason,
      });
    }

    if (path === "/v1/billing/gumroad/redeem" && request.method === "POST") {
      const contentLength = Number(request.headers.get("content-length") ?? "0");
      if (contentLength > MAX_JSON_BODY_BYTES) {
        return json({ error: "Activation payload is too large" }, 413);
      }
      let payload: Record<string, unknown>;
      try {
        payload = (await request.json()) as Record<string, unknown>;
      } catch {
        return json({ error: "Invalid JSON" }, 400);
      }
      const licenseKey =
        typeof payload.license_key === "string" ? payload.license_key.trim() : "";
      const organizationName =
        typeof payload.organization_name === "string"
          ? payload.organization_name
              .replace(/[\u0000-\u001f\u007f]/g, " ")
              .trim()
          : "";
      const product = cleanProductKey(payload.product);
      if (licenseKey.length < 8 || licenseKey.length > 200) {
        return json({ error: "A valid Gumroad license key is required" }, 400);
      }
      if (!product) {
        return json({ error: "Unknown Gumroad product" }, 400);
      }
      if (!organizationName || organizationName.length > 160) {
        return json({ error: "Organization name is required" }, 400);
      }
      const productId = productGumroadId(env, product);
      if (!productId) {
        return json({ error: "Gumroad product is not configured" }, 503);
      }
      const encryptionSecret = env.ESG_GUMROAD_ENCRYPTION_KEY;
      if (!encryptionSecret) {
        return json({ error: "Gumroad activation is not configured" }, 503);
      }
      const verification = await verifyGumroadLicense(env, licenseKey, productId);
      if (verification.state === "unknown") {
        return json({ error: "Could not verify Gumroad license; retry later" }, 503);
      }
      if (verification.state !== "active") {
        return json({ error: "Gumroad license is not active", status: verification.status }, 403);
      }

      const seatLimit = Math.max(
        1,
        Number.parseInt(env.AI_FOUNDING_SEAT_LIMIT || "20", 10) || 20,
      );
      let foundingSeat: number | null = null;
      if (product === "ai") {
        const seatRow = await env.DB.prepare(
          `SELECT MAX(seat_number) AS max_seat
             FROM founding_seats
            WHERE product_id = ?`,
        )
          .bind(productId)
          .first<{ max_seat: number | null }>();
        const nextSeat = Number(seatRow?.max_seat ?? 0) + 1;
        if (nextSeat > seatLimit) {
          return json(
            {
              error:
                `The ${seatLimit}-customer founding plan is sold out. Contact support for the next plan.`,
            },
            409,
          );
        }
        foundingSeat = nextSeat;
      }

      const licenseHash = await sha256Hex(licenseKey);
      const existing = await env.DB.prepare(
        "SELECT id FROM organizations WHERE gumroad_license_hash = ?",
      )
        .bind(licenseHash)
        .first<{ id: string }>();
      if (existing) {
        return json(
          {
            error:
              "This Gumroad license has already been activated. Contact support if the API key was lost.",
          },
          409,
        );
      }

      let encryptedLicense: { ciphertext: string; iv: string };
      try {
        encryptedLicense = await encryptGumroadLicense(licenseKey, encryptionSecret);
      } catch (error) {
        console.error("gumroad_license_encryption_failed", {
          error: error instanceof Error ? error.message : String(error),
        });
        return json({ error: "Could not secure Gumroad license" }, 500);
      }

      const organizationId = `org_${crypto.randomUUID().replaceAll("-", "")}`;
      const keyId = `key_${crypto.randomUUID().replaceAll("-", "")}`;
      const tokenBytes = crypto.getRandomValues(new Uint8Array(32));
      const plan = productPlan(product);
      const apiKey = `${productApiPrefix(product)}${bytesToBase64Url(tokenBytes)}`;
      const keyHash = await sha256Hex(apiKey);
      const createdAt = nowIso();
      const keyName = product === "ai" ? "gumroad-ai-founding" : "gumroad-founding";
      try {
        const statements = [
          env.DB.prepare(
            `INSERT INTO organizations
              (id, name, plan, monthly_document_limit, documents_used,
               usage_period, active, created_at, billing_provider,
               billing_external_id, billing_product_id, billing_status,
               billing_last_checked_at, gumroad_license_hash,
               gumroad_license_ciphertext, gumroad_license_iv,
               billing_started_at)
             VALUES (?, ?, ?, ?, 0, ?, 1, ?, 'gumroad',
                     ?, ?, 'active', ?, ?, ?, ?, ?)`,
          ).bind(
            organizationId,
            organizationName,
            plan,
            PLAN_LIMITS[plan],
            currentPeriod(),
            createdAt,
            verification.saleId ?? licenseHash,
            productId,
            createdAt,
            licenseHash,
            encryptedLicense.ciphertext,
            encryptedLicense.iv,
            createdAt,
          ),
          env.DB.prepare(
            `INSERT INTO api_keys
              (id, organization_id, name, key_hash, prefix, created_at)
             VALUES (?, ?, ?, ?, ?, ?)`,
          ).bind(
            keyId,
            organizationId,
            keyName,
            keyHash,
            apiKey.slice(0, 16),
            createdAt,
          ),
        ];
        if (foundingSeat !== null) {
          statements.push(
            env.DB.prepare(
              `INSERT INTO founding_seats
                (product_id, seat_number, organization_id, license_hash, created_at)
               VALUES (?, ?, ?, ?, ?)`,
            ).bind(
              productId,
              foundingSeat,
              organizationId,
              licenseHash,
              createdAt,
            ),
          );
        }
        await env.DB.batch(statements);
      } catch (error) {
        console.error("gumroad_activation_failed", {
          error: error instanceof Error ? error.message : String(error),
        });
        return json(
          { error: "Could not activate this Gumroad license. It may already be in use." },
          409,
        );
      }
      return json(
        {
          organization_id: organizationId,
          product,
          plan,
          monthly_document_limit: PLAN_LIMITS[plan],
          ...(foundingSeat === null
            ? {}
            : {
                founding_seat_number: foundingSeat,
                founding_seat_limit: seatLimit,
              }),
          api_key_id: keyId,
          api_key: apiKey,
        },
        201,
      );
    }

    if (path === "/v1/billing/stripe-webhook" && request.method === "POST") {
      const secret = env.ESG_STRIPE_WEBHOOK_SECRET;
      if (!secret) return json({ error: "Stripe billing is not configured" }, 503);
      const body = await request.text();
      if (body.length > MAX_JSON_BODY_BYTES) {
        return json({ error: "Webhook payload is too large" }, 413);
      }
      const verified = await verifyStripe(request, body, secret);
      if (!verified.valid || !verified.event) {
        return json({ error: "Invalid Stripe webhook" }, 401);
      }
      const event = verified.event;
      const eventType = String(event.type ?? "");
      const eventId = String(event.id ?? "");
      const object =
        ((event.data as Record<string, unknown> | undefined)?.object as
          | Record<string, unknown>
          | undefined) ?? {};
      const metadata =
        (object.metadata as Record<string, unknown> | undefined) ?? {};
      const organizationId = String(
        metadata.organization_id ?? object.client_reference_id ?? "",
      );
      const plan = sanitizePlan(metadata.plan);
      const activeEvents = new Set([
        "checkout.session.completed",
        "customer.subscription.created",
        "customer.subscription.updated",
      ]);
      if (
        !activeEvents.has(eventType) &&
        eventType !== "customer.subscription.deleted"
      ) {
        return json({ status: "ignored" });
      }
      if (!eventId || !organizationId || !plan) {
        return json({ error: "Stripe metadata is incomplete" }, 400);
      }
      const inserted = await env.DB.prepare(
        `INSERT OR IGNORE INTO billing_events (id, event_type, received_at)
         VALUES (?, ?, ?)`,
      )
        .bind(eventId, eventType, nowIso())
        .run();
      if (Number(inserted.meta.changes ?? 0) === 0) {
        return json({ status: "duplicate" });
      }
      let active = true;
      let billingStatus = "active";
      if (eventType === "customer.subscription.deleted") {
        active = false;
        billingStatus = "ended";
      } else if (eventType === "customer.subscription.updated") {
        const subscriptionStatus = String(object.status ?? "active");
        const cancelAtPeriodEnd = object.cancel_at_period_end === true;
        if (
          new Set(["canceled", "unpaid", "incomplete_expired"]).has(
            subscriptionStatus,
          )
        ) {
          active = false;
          billingStatus = subscriptionStatus;
        } else if (cancelAtPeriodEnd) {
          billingStatus = "cancellation_scheduled";
        }
      }
      const updated = await env.DB.prepare(
        `UPDATE organizations
            SET plan = ?, monthly_document_limit = ?, active = ?,
                billing_status = ?,
                billing_started_at = CASE
                  WHEN billing_started_at IS NULL AND ? != 'trial' THEN ?
                  ELSE billing_started_at
                END
          WHERE id = ?`,
      )
        .bind(
          plan,
          PLAN_LIMITS[plan],
          active ? 1 : 0,
          billingStatus,
          plan,
          nowIso(),
          organizationId,
        )
        .run();
      if (Number(updated.meta.changes ?? 0) === 0) {
        await env.DB.prepare("DELETE FROM billing_events WHERE id = ?")
          .bind(eventId)
          .run();
        return json({ error: "Unknown organization" }, 400);
      }
      return json({ status: "accepted" });
    }

    if (path === "/v1/billing/webhook" && request.method === "POST") {
      const secret = env.ESG_GENERIC_WEBHOOK_SECRET;
      if (!secret) return json({ error: "Billing is not configured" }, 503);
      const body = await request.text();
      if (body.length > MAX_JSON_BODY_BYTES) {
        return json({ error: "Webhook payload is too large" }, 413);
      }
      if (!(await verifyGenericWebhook(request, body, secret))) {
        return json({ error: "Invalid webhook signature" }, 401);
      }
      let payload: Record<string, unknown>;
      try {
        payload = JSON.parse(body) as Record<string, unknown>;
      } catch {
        return json({ error: "Invalid JSON" }, 400);
      }
      const organizationId = String(payload.organization_id ?? "");
      const plan = sanitizePlan(payload.plan);
      const event = String(payload.event ?? "");
      if (!organizationId || !plan || !event) {
        return json({ error: "Billing metadata is incomplete" }, 400);
      }
      let active: boolean;
      let billingStatus: string;
      if (event === "subscription.cancelled") {
        active = true;
        billingStatus = "cancellation_scheduled";
      } else if (event === "subscription.ended") {
        active = false;
        billingStatus = "ended";
      } else if (
        event === "subscription.activated" ||
        event === "subscription.updated"
      ) {
        active = true;
        billingStatus = "active";
      } else {
        return json({ error: "Unsupported billing event" }, 400);
      }
      await env.DB.prepare(
        `UPDATE organizations
            SET plan = ?, monthly_document_limit = ?, active = ?,
                billing_status = ?,
                billing_started_at = CASE
                  WHEN billing_started_at IS NULL AND ? != 'trial' THEN ?
                  ELSE billing_started_at
                END
          WHERE id = ?`,
      )
        .bind(
          plan,
          PLAN_LIMITS[plan],
          active ? 1 : 0,
          billingStatus,
          plan,
          nowIso(),
          organizationId,
        )
        .run();
      return json({ status: "accepted" });
    }

    const organization = await authenticate(request, env);
    if (!organization) return json({ error: "Invalid or missing API key" }, 401);

    if (path === "/v1/account" && request.method === "GET") {
      return json({
        id: organization.id,
        name: organization.name,
        plan: organization.plan,
        allowed_capabilities: allowedCapabilitiesForPlan(organization.plan),
        allowed_audit_modes: allowedModesForPlan(organization.plan),
        governance_scopes: GOVERNANCE_SCOPES,
        multi_agent_module:
          allowedCapabilitiesForPlan(organization.plan).length > 0,
        active: Boolean(organization.active),
        billing_provider: organization.billing_provider ?? null,
        billing_status: organization.billing_status ?? null,
        billing_started_at: organization.billing_started_at ?? null,
        monthly_document_limit: organization.monthly_document_limit,
        documents_used: organization.documents_used,
        remaining_documents: Math.max(
          0,
          organization.monthly_document_limit - organization.documents_used,
        ),
        monitor_source_limit: PLAN_MONITOR_SOURCE_LIMITS[organization.plan],
        exit_assessment_limit:
          PLAN_EXIT_ASSESSMENT_LIMITS[organization.plan],
        usage_period: organization.usage_period,
      });
    }

    if (path === "/v1/billing/checkout" && request.method === "POST") {
      const contentLength = Number(request.headers.get("content-length") ?? "0");
      if (contentLength > MAX_JSON_BODY_BYTES) {
        return json({ error: "Billing payload is too large" }, 413);
      }
      let payload: Record<string, unknown>;
      try {
        payload = (await request.json()) as Record<string, unknown>;
      } catch {
        return json({ error: "Invalid JSON" }, 400);
      }
      const plan = payload.plan;
      if (plan !== "starter" && plan !== "pro") {
        return json({ error: "plan must be starter or pro" }, 400);
      }
      const secret = env.STRIPE_SECRET_KEY;
      if (!secret) return json({ error: "Stripe billing is not configured" }, 503);
      const priceId =
        plan === "starter" ? env.STRIPE_PRICE_STARTER : env.STRIPE_PRICE_PRO;
      if (!priceId) return json({ error: "Stripe price is not configured" }, 503);

      const form = new URLSearchParams({
        mode: "subscription",
        "line_items[0][price]": priceId,
        "line_items[0][quantity]": "1",
        success_url: `${env.PUBLIC_BASE_URL}/?checkout=success`,
        cancel_url: `${env.PUBLIC_BASE_URL}/?checkout=cancelled`,
        client_reference_id: organization.id,
        "metadata[organization_id]": organization.id,
        "metadata[plan]": plan,
        "subscription_data[metadata][organization_id]": organization.id,
        "subscription_data[metadata][plan]": plan,
        allow_promotion_codes: "true",
      });
      const response = await fetch("https://api.stripe.com/v1/checkout/sessions", {
        method: "POST",
        headers: {
          authorization: `Bearer ${secret}`,
          "content-type": "application/x-www-form-urlencoded",
        },
        body: form,
      });
      let result: Record<string, unknown>;
      try {
        result = (await response.json()) as Record<string, unknown>;
      } catch {
        return json({ error: "Stripe returned an invalid response" }, 502);
      }
      if (!response.ok) {
        console.error("stripe_checkout_failed", {
          status: response.status,
          error:
            typeof result.error === "object" && result.error
              ? String((result.error as Record<string, unknown>).type ?? "")
              : "",
        });
        return json({ error: "Could not create checkout session" }, 502);
      }
      const checkoutUrl = typeof result.url === "string" ? result.url : "";
      const sessionId = typeof result.id === "string" ? result.id : "";
      if (!checkoutUrl || !sessionId) {
        return json({ error: "Stripe returned an invalid checkout session" }, 502);
      }
      return json({ checkout_url: checkoutUrl, session_id: sessionId }, 201);
    }

    if (path === "/v1/audits" && request.method === "POST") {
      const auditMode = cleanAuditMode(request.headers.get("x-esg-mode"));
      if (!auditMode) {
        return json(
          {
            error:
              "X-ESG-Mode must be commitment, recursive-freedom, ai-revisability, evidence-pack, ai-change-monitor, or ai-exit-assurance",
          },
          400,
        );
      }
      if (!planAllowsMode(organization.plan, auditMode)) {
        return json({ error: "This product does not include that audit mode" }, 403);
      }
      const archiveMode =
        auditMode === "evidence-pack" || auditMode === "ai-exit-assurance";
      const monitorMode = auditMode === "ai-change-monitor";
      const contentLength = Number(request.headers.get("content-length") ?? "0");
      const maxUpload = Number(
        archiveMode
          ? env.MAX_EVIDENCE_PACK_BYTES
          : monitorMode
            ? env.MAX_MONITOR_REQUEST_BYTES
            : env.MAX_UPLOAD_BYTES,
      );
      if (!contentLength) return json({ error: "Content-Length is required" }, 411);
      if (contentLength > maxUpload) return json({ error: "Upload is too large" }, 413);
      if (!request.body) return json({ error: "Upload body is required" }, 400);
      const filename = cleanFilename(
        request.headers.get("x-esg-filename"),
        archiveMode,
        monitorMode,
      );
      if (!filename) {
        return json(
          {
            error: archiveMode
              ? "X-ESG-Filename must be a ZIP archive for this mode"
              : monitorMode
                ? "X-ESG-Filename must be a JSON request for monitor mode"
                : "X-ESG-Filename must be PDF, DOCX, TXT, Markdown, or HTML",
          },
          400,
        );
      }
      const auditProfile =
        auditMode === "ai-revisability"
          ? cleanReviewProfile(request.headers.get("x-esg-profile"))
          : "general";
      if (!auditProfile) {
        return json({ error: "Unknown AI review profile" }, 400);
      }
      const auditScope = cleanGovernanceScope(
        request.headers.get("x-esg-scope"),
      );
      if (!auditScope) {
        return json({ error: "Unknown governance scope" }, 400);
      }
      const weights = request.headers.get("x-esg-weights") ?? "default";
      if (
        auditMode === "commitment" &&
        !["default", "obs-priority", "enf-priority", "rev-priority", "esg-balanced"].includes(
          weights,
        )
      ) {
        return json({ error: "Unknown weight preset" }, 400);
      }
      const contentType =
        request.headers.get("content-type") ?? "application/octet-stream";
      if (archiveMode && contentType !== "application/zip") {
        return json({ error: "Archive modes require application/zip" }, 415);
      }
      if (monitorMode && !contentType.startsWith("application/json")) {
        return json({ error: "Monitor mode requires application/json" }, 415);
      }
      const jobId = `job_${crypto.randomUUID().replaceAll("-", "")}`;
      const uploadKey = `orgs/${organization.id}/uploads/${jobId}/${filename}`;
      const reserved = await reserveJob(
        env,
        organization.id,
        jobId,
        filename,
        contentType,
        contentLength,
        uploadKey,
        weights,
        auditMode,
        auditProfile,
        auditScope,
      );
      if (!reserved) return json({ error: "Monthly document quota exhausted" }, 429);
      try {
        await env.REPORTS.put(uploadKey, request.body, {
          httpMetadata: { contentType },
          customMetadata: {
            organization_id: organization.id,
            job_id: jobId,
          },
        });
        await env.AUDIT_QUEUE.send({ job_id: jobId });
      } catch (error) {
        await refundReservation(
          env,
          jobId,
          error instanceof Error ? error.message : String(error),
        );
        await env.REPORTS.delete(uploadKey);
        return json({ error: "Could not queue audit" }, 500);
      }
      const job = await env.DB.prepare("SELECT * FROM audit_jobs WHERE id = ?")
        .bind(jobId)
        .first<AuditJob>();
      if (!job) return json({ error: "Could not create audit job" }, 500);
      return json(
        {
          ...jobPayload(job),
          poll_url: `/v1/audits/${jobId}`,
          report_url: `/v1/audits/${jobId}/report`,
        },
        202,
      );
    }

    const jobMatch = /^\/v1\/audits\/([^/]+)(\/report)?$/.exec(path);
    if (jobMatch) {
      const [, jobId, reportSuffix] = jobMatch;
      const job = await env.DB.prepare(
        "SELECT * FROM audit_jobs WHERE id = ? AND organization_id = ?",
      )
        .bind(jobId, organization.id)
        .first<AuditJob>();
      if (!job) return json({ error: "Audit job not found" }, 404);
      if (request.method === "GET" && !reportSuffix) return json(jobPayload(job));
      if (request.method === "GET" && reportSuffix) {
        if (job.status !== "completed") {
          return json({ error: "Audit report is not ready" }, 409);
        }
        if (!job.report_key) return json({ error: "Audit report has expired" }, 410);
        const object = await env.REPORTS.get(job.report_key);
        if (!object?.body) return json({ error: "Audit report has expired" }, 410);
        return new Response(object.body, {
          headers: {
            "content-type": "application/json; charset=utf-8",
            "content-disposition": `inline; filename="${jobId}.json"`,
            "cache-control": "no-store",
            "x-content-type-options": "nosniff",
          },
        });
      }
      if (request.method === "DELETE") {
        await env.DB.prepare(
          `UPDATE audit_jobs
              SET status = 'cancelled', completed_at = ?
            WHERE id = ? AND organization_id = ?
              AND status IN ('queued', 'running', 'failed', 'completed')`,
        )
          .bind(nowIso(), jobId, organization.id)
          .run();
        const keys = [job.upload_key, job.report_key].filter(
          (key): key is string => Boolean(key),
        );
        if (keys.length) await env.REPORTS.delete(keys);
        try {
          const container = env.AUDIT_CONTAINER.getByName(
            jobId,
          ) as DurableObjectStub<AuditContainer>;
          await container.stopContainer();
        } catch (error) {
          console.error("audit_container_stop_failed", {
            job_id: jobId,
            error: error instanceof Error ? error.message : String(error),
          });
        }
        return new Response(null, { status: 204, headers: jsonHeaders });
      }
    }

    return json({ error: "Not found" }, 404);
  },

  async queue(
    batch: MessageBatch<QueueJob>,
    env: Env,
  ): Promise<void> {
    for (const message of batch.messages) {
      try {
        await processQueueMessage(message, env);
      } catch (error) {
        console.error("queue_job_failed", {
          job_id: message.body.job_id,
          error: error instanceof Error ? error.message : String(error),
        });
        message.retry({ delaySeconds: Math.min(120, 30 * message.attempts) });
      }
    }
  },

  async scheduled(
    controller: ScheduledController,
    env: Env,
  ): Promise<void> {
    const knownCron =
      controller.cron === BILLING_SYNC_CRON ||
      controller.cron === RETENTION_CRON;
    if (knownCron === false || controller.cron === BILLING_SYNC_CRON) {
      try {
        await syncGumroadBilling(env);
      } catch (error) {
        console.error("gumroad_billing_job_failed", {
          error: error instanceof Error ? error.message : String(error),
        });
      }
    }
    if (knownCron === false || controller.cron === RETENTION_CRON) {
      const retentionDays = Number(env.REPORT_RETENTION_DAYS);
      const cutoff = new Date(
        Date.now() - retentionDays * 24 * 60 * 60 * 1000,
      ).toISOString();
      const expired = await env.DB.prepare(
        `SELECT id, report_key FROM audit_jobs
          WHERE status = 'completed' AND completed_at < ?
            AND report_key IS NOT NULL
          LIMIT 200`,
      )
        .bind(cutoff)
        .all<{ id: string; report_key: string }>();
      const keys = expired.results.map((row) => row.report_key);
      if (keys.length) {
        await env.REPORTS.delete(keys);
        await env.DB.batch(
          expired.results.map((row) =>
            env.DB.prepare(
              "UPDATE audit_jobs SET report_key = NULL WHERE id = ?",
            ).bind(row.id),
          ),
        );
      }
      const abandoned = await env.DB.prepare(
        `SELECT id, upload_key FROM audit_jobs
          WHERE status IN ('failed', 'cancelled') AND completed_at < ?
          LIMIT 200`,
      )
        .bind(cutoff)
        .all<{ id: string; upload_key: string }>();
      const abandonedKeys = abandoned.results.map((row) => row.upload_key);
      if (abandonedKeys.length) await env.REPORTS.delete(abandonedKeys);

      const metadataRetentionDays = Number(env.JOB_METADATA_RETENTION_DAYS);
      const metadataCutoff = new Date(
        Date.now() - metadataRetentionDays * 24 * 60 * 60 * 1000,
      ).toISOString();
      await env.DB.prepare(
        `DELETE FROM audit_jobs
          WHERE id IN (
            SELECT id FROM audit_jobs
             WHERE status IN ('completed', 'failed', 'cancelled')
               AND created_at < ?
             LIMIT 200
          )`,
      )
        .bind(metadataCutoff)
        .run();
    }
  },
} satisfies ExportedHandler<Env, QueueJob>;
