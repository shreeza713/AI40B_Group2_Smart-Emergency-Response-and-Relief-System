-- Safe migration to create the structured emergency_reports table in responza_db.
-- Does not drop or modify any existing tables or records.

CREATE TABLE IF NOT EXISTS emergency_reports (
    id INT NOT NULL AUTO_INCREMENT,
    reference_id VARCHAR(32) NOT NULL,
    user_id INT NOT NULL,
    emergency_type VARCHAR(60) NOT NULL,
    severity ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL,
    description TEXT NOT NULL,
    location VARCHAR(255) NOT NULL,
    latitude DECIMAL(10, 7) NULL,
    longitude DECIMAL(10, 7) NULL,
    submitted_at DATETIME NOT NULL,
    is_duplicate TINYINT(1) NOT NULL DEFAULT 0,
    duplicate_of VARCHAR(32) NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'Submitted',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_emergency_reports_reference_id (reference_id),
    KEY idx_emergency_reports_user_id (user_id),
    KEY idx_emergency_reports_type_submitted (emergency_type, submitted_at),
    KEY idx_emergency_reports_coords (latitude, longitude),
    KEY idx_emergency_reports_duplicate_of (duplicate_of),
    CONSTRAINT fk_emergency_reports_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
