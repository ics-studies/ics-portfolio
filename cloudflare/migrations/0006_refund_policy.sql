ALTER TABLE organizations ADD COLUMN billing_started_at TEXT;

UPDATE organizations
SET billing_started_at = created_at
WHERE billing_provider IS NOT NULL
  AND billing_started_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_audit_jobs_org_mode_status
  ON audit_jobs(organization_id, audit_mode, status, created_at);
