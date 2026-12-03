ALTER TABLE audit_jobs
  ADD COLUMN audit_scope TEXT NOT NULL DEFAULT 'single_system';
