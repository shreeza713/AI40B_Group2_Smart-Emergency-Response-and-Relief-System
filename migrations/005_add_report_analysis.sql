-- Analysis columns for urgency, spam, and false report checks.
ALTER TABLE emergency_reports
    ADD COLUMN auto_severity ENUM('Low','Medium','High','Critical') NULL;

ALTER TABLE emergency_reports
    ADD COLUMN confidence INT NOT NULL DEFAULT 0;

ALTER TABLE emergency_reports
    ADD COLUMN urgency_score INT NOT NULL DEFAULT 0;

ALTER TABLE emergency_reports
    ADD COLUMN urgency_label VARCHAR(12) NOT NULL DEFAULT 'Normal';

ALTER TABLE emergency_reports
    ADD COLUMN is_urgent TINYINT(1) NOT NULL DEFAULT 0;

ALTER TABLE emergency_reports
    ADD COLUMN escalated TINYINT(1) NOT NULL DEFAULT 0;

ALTER TABLE emergency_reports
    ADD COLUMN spam_score INT NOT NULL DEFAULT 0;

ALTER TABLE emergency_reports
    ADD COLUMN is_spam TINYINT(1) NOT NULL DEFAULT 0;

ALTER TABLE emergency_reports
    ADD COLUMN is_false TINYINT(1) NOT NULL DEFAULT 0;

-- Dispatcher override columns.
ALTER TABLE emergency_reports
    ADD COLUMN override_severity ENUM('Low','Medium','High','Critical') NULL;

ALTER TABLE emergency_reports
    ADD COLUMN override_by VARCHAR(120) NULL;

ALTER TABLE emergency_reports
    ADD COLUMN override_at DATETIME NULL;

-- One row per flag reason so a report can show multiple reasons.
CREATE TABLE IF NOT EXISTS report_flags (
    id INT NOT NULL AUTO_INCREMENT,
    report_id INT NOT NULL,
    flag_type VARCHAR(16) NOT NULL,
    reason VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_report_flags_report_id (report_id),
    CONSTRAINT fk_report_flags_report
        FOREIGN KEY (report_id) REFERENCES emergency_reports (id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
