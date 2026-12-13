-- Safe migration to create the preparedness_resources table in responza_db.
-- Does not drop or modify any existing tables or records.

CREATE TABLE IF NOT EXISTS preparedness_resources (
    id INT NOT NULL AUTO_INCREMENT,
    title VARCHAR(160) NOT NULL,
    description VARCHAR(600) NOT NULL,
    disaster_type VARCHAR(80) NOT NULL,
    resource_type ENUM('Text', 'Video', 'Infographic') NOT NULL,
    content TEXT NULL,
    file_path VARCHAR(255) NULL,
    original_filename VARCHAR(255) NULL,
    mime_type VARCHAR(120) NULL,
    file_size INT NULL,
    uploaded_by INT NULL,
    upload_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_prep_disaster_type (disaster_type),
    KEY idx_prep_resource_type (resource_type),
    KEY idx_prep_upload_date (upload_date),
    KEY idx_prep_uploaded_by (uploaded_by),
    CONSTRAINT fk_prep_uploaded_by
        FOREIGN KEY (uploaded_by) REFERENCES users (id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
