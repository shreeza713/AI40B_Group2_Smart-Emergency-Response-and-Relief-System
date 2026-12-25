-- Safe migration to create the first_aid_guides table in responza_db.
-- Does not drop or modify any existing tables or records.

CREATE TABLE IF NOT EXISTS first_aid_guides (
    id INT NOT NULL AUTO_INCREMENT,
    slug VARCHAR(64) NOT NULL,
    sort_order INT NOT NULL DEFAULT 1,
    urgency VARCHAR(32) NOT NULL DEFAULT 'High',
    icon_category VARCHAR(80) NOT NULL,
    related_disaster_type VARCHAR(80) NULL,
    title_en VARCHAR(160) NOT NULL,
    title_ne VARCHAR(200) NOT NULL,
    summary_en VARCHAR(400) NOT NULL,
    summary_ne VARCHAR(500) NOT NULL,
    warning_en TEXT NOT NULL,
    warning_ne TEXT NOT NULL,
    steps_json JSON NOT NULL,
    avoid_json JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_first_aid_slug (slug),
    KEY idx_first_aid_sort (sort_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
