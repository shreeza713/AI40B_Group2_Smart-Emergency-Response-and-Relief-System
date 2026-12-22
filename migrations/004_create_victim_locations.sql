-- Safe migration to store live victim locations (US 3.1).
-- One current position per emergency report.

CREATE TABLE IF NOT EXISTS victim_locations (
    report_id INT NOT NULL,
    latitude DECIMAL(10, 7) NOT NULL,
    longitude DECIMAL(10, 7) NOT NULL,
    accuracy_m INT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (report_id),
    KEY idx_victim_locations_updated_at (updated_at),
    CONSTRAINT fk_victim_locations_report
        FOREIGN KEY (report_id) REFERENCES emergency_reports (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
