CREATE TABLE IF NOT EXISTS regions (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(120) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_regions_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS incident_types (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(80) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_incident_types_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS response_time_metrics (
    id INT NOT NULL AUTO_INCREMENT,
    region_id INT NOT NULL,
    incident_type_id INT NOT NULL,
    reported_at DATETIME NOT NULL,
    responded_at DATETIME NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_rtm_reported_at (reported_at),
    KEY idx_rtm_region_id (region_id),
    KEY idx_rtm_incident_type_id (incident_type_id),
    CONSTRAINT fk_rtm_region
        FOREIGN KEY (region_id) REFERENCES regions (id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_rtm_incident_type
        FOREIGN KEY (incident_type_id) REFERENCES incident_types (id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO regions (name)
VALUES ('Kathmandu'), ('Lalitpur'), ('Bhaktapur');

INSERT IGNORE INTO incident_types (name)
VALUES
    ('Fire'),
    ('Medical Emergency'),
    ('Road Accident'),
    ('Flood'),
    ('Landslide'),
    ('Earthquake');
