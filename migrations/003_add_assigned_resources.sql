-- Safe migration to support assigned_resources and status indexing on emergency_reports.
-- Applied idempotently by migrate_db.py without deleting any records.

ALTER TABLE emergency_reports
    ADD COLUMN assigned_resources VARCHAR(255) NULL AFTER status,
    ADD KEY idx_emergency_reports_status (status);
