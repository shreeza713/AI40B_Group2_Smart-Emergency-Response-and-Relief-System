-- =============================================================================
-- ResponZa Database Setup (MySQL 8.0) - normalized (3NF) schema
-- -----------------------------------------------------------------------------
-- Safe to run in MySQL Workbench: File > Open SQL Script > execute (lightning).
-- Safe to run more than once. It does not DROP tables or delete data.
--
-- Design:
--   * Lookup tables hold every list of allowed values (roles, severities,
--     statuses, types, categories, themes, ...). App tables refer to them
--     with FOREIGN KEYs instead of repeating free-text values.
--   * Foreign keys make every relationship explicit and enforce integrity.
--   * Existing data in responza_db is kept as-is.
-- =============================================================================

CREATE DATABASE IF NOT EXISTS responza_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE responza_db;

SET NAMES utf8mb4;

-- =============================================================================
-- 1. REFERENCE / LOOKUP TABLES (3NF domain tables)
-- =============================================================================

CREATE TABLE IF NOT EXISTS roles (
    role_name VARCHAR(20) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (role_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS themes (
    theme_name VARCHAR(20) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (theme_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS font_scales (
    font_scale_name VARCHAR(10) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (font_scale_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS emergency_types (
    emergency_type_name VARCHAR(60) NOT NULL,
    description VARCHAR(255) NOT NULL,
    PRIMARY KEY (emergency_type_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS severities (
    severity_name VARCHAR(16) NOT NULL,
    rank_no TINYINT UNSIGNED NOT NULL,
    PRIMARY KEY (severity_name),
    UNIQUE KEY uq_severities_rank (rank_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS report_statuses (
    status_name VARCHAR(40) NOT NULL,
    is_closed TINYINT(1) NOT NULL DEFAULT 0,
    PRIMARY KEY (status_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS disaster_types (
    disaster_type_name VARCHAR(80) NOT NULL,
    description VARCHAR(255) NOT NULL,
    PRIMARY KEY (disaster_type_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS resource_types (
    resource_type_name VARCHAR(16) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (resource_type_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS alert_levels (
    alert_level_name VARCHAR(16) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (alert_level_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS notification_sources (
    source_name VARCHAR(32) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (source_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS delivery_statuses (
    status_name VARCHAR(32) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (status_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS item_categories (
    category_name VARCHAR(60) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (category_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS movement_types (
    movement_type_name VARCHAR(8) NOT NULL,
    description VARCHAR(120) NOT NULL,
    PRIMARY KEY (movement_type_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- 2. CORE TABLES
-- =============================================================================

-- Users. role, theme_preference, and font_scale reference lookup tables.
CREATE TABLE IF NOT EXISTS users (
    id INT NOT NULL AUTO_INCREMENT,
    full_name VARCHAR(120) NOT NULL DEFAULT '',
    email VARCHAR(255) NULL,
    phone VARCHAR(20) NULL,
    password_hash VARCHAR(255) NOT NULL DEFAULT '',
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    is_verified TINYINT(1) NOT NULL DEFAULT 0,
    failed_login_attempts INT NOT NULL DEFAULT 0,
    locked_until DATETIME NULL,
    otp_hash VARCHAR(255) NULL,
    otp_purpose VARCHAR(32) NULL,
    otp_expires_at DATETIME NULL,
    otp_attempts INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    department VARCHAR(100) NULL,
    theme_preference VARCHAR(20) NOT NULL DEFAULT 'light',
    email_alerts TINYINT(1) NOT NULL DEFAULT 1,
    sms_alerts TINYINT(1) NOT NULL DEFAULT 0,
    font_scale VARCHAR(10) NOT NULL DEFAULT 'normal',
    reduce_motion TINYINT(1) NOT NULL DEFAULT 0,
    profile_photo VARCHAR(255) NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email),
    UNIQUE KEY uq_users_phone (phone),
    KEY idx_users_role (role),
    KEY idx_users_theme (theme_preference),
    KEY idx_users_font_scale (font_scale),
    CONSTRAINT fk_users_role
        FOREIGN KEY (role) REFERENCES roles (role_name)
        ON UPDATE CASCADE,
    CONSTRAINT fk_users_theme
        FOREIGN KEY (theme_preference) REFERENCES themes (theme_name)
        ON UPDATE CASCADE,
    CONSTRAINT fk_users_font_scale
        FOREIGN KEY (font_scale) REFERENCES font_scales (font_scale_name)
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Trusted emergency contacts belong to one user.
CREATE TABLE IF NOT EXISTS trusted_emergency_contacts (
    id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(32) NOT NULL,
    relationship VARCHAR(60) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY ix_trusted_contacts_user_created (user_id, created_at, id),
    CONSTRAINT fk_trusted_contacts_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Emergency reports. emergency_type, severity, and status reference lookup tables.
-- duplicate_of is a self-reference to another report's reference_id.
CREATE TABLE IF NOT EXISTS emergency_reports (
    id INT NOT NULL AUTO_INCREMENT,
    reference_id VARCHAR(32) NOT NULL,
    user_id INT NOT NULL,
    emergency_type VARCHAR(60) NOT NULL,
    severity VARCHAR(16) NOT NULL,
    description TEXT NOT NULL,
    location VARCHAR(255) NOT NULL,
    latitude DECIMAL(10, 7) NULL,
    longitude DECIMAL(10, 7) NULL,
    submitted_at DATETIME NOT NULL,
    is_duplicate TINYINT(1) NOT NULL DEFAULT 0,
    duplicate_of VARCHAR(32) NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'Submitted',
    assigned_resources VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_emergency_reports_reference_id (reference_id),
    KEY idx_emergency_reports_user_id (user_id),
    KEY idx_emergency_reports_type_submitted (emergency_type, submitted_at),
    KEY idx_emergency_reports_coords (latitude, longitude),
    KEY idx_emergency_reports_duplicate_of (duplicate_of),
    KEY idx_emergency_reports_status (status),
    KEY idx_emergency_reports_severity (severity),
    CONSTRAINT fk_emergency_reports_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_emergency_reports_type
        FOREIGN KEY (emergency_type) REFERENCES emergency_types (emergency_type_name)
        ON UPDATE CASCADE,
    CONSTRAINT fk_emergency_reports_severity
        FOREIGN KEY (severity) REFERENCES severities (severity_name)
        ON UPDATE CASCADE,
    CONSTRAINT fk_emergency_reports_status
        FOREIGN KEY (status) REFERENCES report_statuses (status_name)
        ON UPDATE CASCADE,
    CONSTRAINT fk_emergency_reports_duplicate
        FOREIGN KEY (duplicate_of) REFERENCES emergency_reports (reference_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- One live position per emergency report.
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

-- Preparedness resources. disaster_type and resource_type reference lookup tables.
CREATE TABLE IF NOT EXISTS preparedness_resources (
    id INT NOT NULL AUTO_INCREMENT,
    title VARCHAR(160) NOT NULL,
    description VARCHAR(600) NOT NULL,
    disaster_type VARCHAR(80) NOT NULL,
    resource_type VARCHAR(16) NOT NULL,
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
        ON UPDATE CASCADE,
    CONSTRAINT fk_prep_disaster_type
        FOREIGN KEY (disaster_type) REFERENCES disaster_types (disaster_type_name)
        ON UPDATE CASCADE,
    CONSTRAINT fk_prep_resource_type
        FOREIGN KEY (resource_type) REFERENCES resource_types (resource_type_name)
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Site-wide announcements. severity references alert_levels.
CREATE TABLE IF NOT EXISTS site_announcements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    severity VARCHAR(16) NOT NULL DEFAULT 'info',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_by VARCHAR(160) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY idx_site_announcements_severity (severity),
    CONSTRAINT fk_site_announcements_severity
        FOREIGN KEY (severity) REFERENCES alert_levels (alert_level_name)
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- In-app notifications. source, severity, and delivery_status reference lookup tables.
CREATE TABLE IF NOT EXISTS notifications (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id VARCHAR(64) NOT NULL,
    source VARCHAR(32) NOT NULL,
    source_hash CHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    area VARCHAR(255) NOT NULL DEFAULT '',
    message TEXT NOT NULL,
    severity VARCHAR(16) NOT NULL DEFAULT 'info',
    link VARCHAR(512) NULL,
    delivery_status VARCHAR(32) NOT NULL DEFAULT 'recorded',
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_notifications_source (user_id, source, source_hash),
    KEY ix_notifications_inbox (user_id, is_read, created_at),
    KEY idx_notifications_source (source),
    KEY idx_notifications_severity (severity),
    KEY idx_notifications_delivery (delivery_status),
    CONSTRAINT fk_notifications_source
        FOREIGN KEY (source) REFERENCES notification_sources (source_name)
        ON UPDATE CASCADE,
    CONSTRAINT fk_notifications_severity
        FOREIGN KEY (severity) REFERENCES alert_levels (alert_level_name)
        ON UPDATE CASCADE,
    CONSTRAINT fk_notifications_delivery
        FOREIGN KEY (delivery_status) REFERENCES delivery_statuses (status_name)
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Relief camps and their inventory.
CREATE TABLE IF NOT EXISTS relief_camps (
    id INT NOT NULL AUTO_INCREMENT,
    camp_name VARCHAR(120) NOT NULL,
    location VARCHAR(255) NULL,
    capacity INT NULL,
    occupancy INT NOT NULL DEFAULT 0,
    camp_status VARCHAR(20) NOT NULL DEFAULT 'Open',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_relief_camps_name (camp_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS relief_inventory (
    id INT NOT NULL AUTO_INCREMENT,
    camp_id INT NOT NULL,
    item_name VARCHAR(120) NOT NULL,
    category VARCHAR(60) NOT NULL,
    quantity INT NOT NULL DEFAULT 0,
    min_stock INT NOT NULL DEFAULT 0,
    unit VARCHAR(32) NOT NULL DEFAULT 'units',
    barcode VARCHAR(100) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_inventory_camp_item (camp_id, item_name),
    UNIQUE KEY uq_inventory_barcode (barcode),
    KEY idx_inventory_camp (camp_id),
    KEY idx_inventory_category (category),
    CONSTRAINT fk_inventory_camp
        FOREIGN KEY (camp_id) REFERENCES relief_camps (id)
        ON UPDATE CASCADE,
    CONSTRAINT fk_inventory_category
        FOREIGN KEY (category) REFERENCES item_categories (category_name)
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS inventory_transactions (
    id INT NOT NULL AUTO_INCREMENT,
    item_id INT NOT NULL,
    movement_type VARCHAR(8) NOT NULL,
    quantity INT NOT NULL,
    notes VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_inv_tx_item (item_id),
    KEY idx_inv_tx_type (movement_type),
    CONSTRAINT fk_inventory_transactions_item
        FOREIGN KEY (item_id) REFERENCES relief_inventory (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_inventory_transactions_type
        FOREIGN KEY (movement_type) REFERENCES movement_types (movement_type_name)
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS user_roles (
    user_id INT NOT NULL,
    role_name VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, role_name),
    KEY idx_user_roles_role (role_name),
    CONSTRAINT fk_user_roles_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_user_roles_role
        FOREIGN KEY (role_name) REFERENCES roles (role_name)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS donations (
    id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    donor_name VARCHAR(120) NOT NULL,
    donation_type VARCHAR(16) NOT NULL DEFAULT 'Cash',
    amount DECIMAL(12, 2) NULL,
    item_name VARCHAR(160) NULL,
    quantity INT NULL,
    note VARCHAR(255) NULL,
    receipt_no VARCHAR(40) NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'pending',
    verified_amount DECIMAL(12, 2) NULL,
    verified_item_name VARCHAR(160) NULL,
    verified_quantity INT NULL,
    review_note VARCHAR(255) NULL,
    reviewed_by INT NULL,
    reviewed_at TIMESTAMP NULL DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_donations_receipt_no (receipt_no),
    KEY idx_donations_user (user_id),
    KEY idx_donations_status (status, created_at),
    CONSTRAINT fk_donations_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS donation_payment_settings (
    id TINYINT UNSIGNED NOT NULL,
    cash_location VARCHAR(255) NOT NULL DEFAULT '',
    cash_phone VARCHAR(32) NOT NULL DEFAULT '',
    online_provider VARCHAR(100) NOT NULL DEFAULT '',
    online_account_name VARCHAR(120) NOT NULL DEFAULT '',
    online_account_number VARCHAR(64) NOT NULL DEFAULT '',
    online_qr_payload TEXT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS response_feedback (
    id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    report_reference VARCHAR(32) NULL,
    rating TINYINT NOT NULL,
    comments VARCHAR(600) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_feedback_user (user_id),
    CONSTRAINT fk_feedback_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- 3. SEED LOOKUP DATA
-- =============================================================================

INSERT INTO roles (role_name, description) VALUES
    ('admin', 'Administrator with full access'),
    ('user', 'Registered public user'),
    ('public', 'Public / Community Member'),
    ('victim', 'Victim / Displaced Person'),
    ('volunteer', 'Volunteer'),
    ('responder', 'Responder'),
    ('donor', 'Donor'),
    ('camp_coordinator', 'Relief Camp Coordinator'),
    ('hospital_admin', 'Hospital Administrator'),
    ('dispatcher', 'Dispatcher'),
    ('moderator', 'Moderator'),
    ('relief_planner', 'Relief Planner'),
    ('researcher', 'Researcher / NGO')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO themes (theme_name, description) VALUES
    ('light', 'Light appearance'),
    ('dark', 'Dark appearance'),
    ('system', 'Follow device setting'),
    ('ocean', 'Ocean appearance'),
    ('warm', 'Warm appearance')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO font_scales (font_scale_name, description) VALUES
    ('normal', 'Default text size'),
    ('large', 'Larger text size')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO emergency_types (emergency_type_name, description) VALUES
    ('Fire', 'Fire or smoke emergency'),
    ('Medical Emergency', 'Injury or illness needing medical help'),
    ('Road Accident', 'Vehicle collision or road crash'),
    ('Flood', 'Flooding or rising water'),
    ('Landslide', 'Landslide or falling debris'),
    ('Earthquake', 'Earthquake or structural shaking'),
    ('Building Collapse', 'Building or structure collapse'),
    ('Rescue Required', 'Person or animal trapped and needs rescue'),
    ('Other', 'Other emergency')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO severities (severity_name, rank_no) VALUES
    ('Low', 1),
    ('Medium', 2),
    ('High', 3),
    ('Critical', 4)
ON DUPLICATE KEY UPDATE rank_no = VALUES(rank_no);

INSERT INTO report_statuses (status_name, is_closed) VALUES
    ('Submitted', 0),
    ('Pending', 0),
    ('Active', 0),
    ('In Progress', 0),
    ('Resolved', 1),
    ('Closed', 1)
ON DUPLICATE KEY UPDATE is_closed = VALUES(is_closed);

INSERT INTO disaster_types (disaster_type_name, description) VALUES
    ('Earthquake', 'Earthquake preparedness'),
    ('Flood', 'Flood preparedness'),
    ('Fire', 'Fire safety'),
    ('Landslide', 'Landslide safety'),
    ('Storm and Extreme Weather', 'Storm and extreme weather safety'),
    ('Road Accident', 'Road accident safety'),
    ('General Emergency Preparedness', 'General emergency readiness')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO resource_types (resource_type_name, description) VALUES
    ('Text', 'Written guide or PDF'),
    ('Video', 'Video resource'),
    ('Infographic', 'Image infographic')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO alert_levels (alert_level_name, description) VALUES
    ('info', 'General information'),
    ('advisory', 'Advisory notice'),
    ('warning', 'Warning that needs attention'),
    ('critical', 'Critical danger')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO notification_sources (source_name, description) VALUES
    ('official_alert', 'Official alert feed')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO delivery_statuses (status_name, description) VALUES
    ('recorded', 'Stored notification'),
    ('active', 'Active alert notification'),
    ('delivered', 'Delivered notification'),
    ('dismissed', 'Dismissed by the user')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO item_categories (category_name, description) VALUES
    ('Food', 'Food and dry rations'),
    ('Water', 'Drinking water'),
    ('Medical', 'Medicine and first aid'),
    ('Shelter', 'Tents, tarpaulins, and blankets'),
    ('Clothing', 'Clothes and footwear'),
    ('Hygiene', 'Hygiene and sanitation items'),
    ('Tools', 'Tools and rescue equipment'),
    ('Other', 'Other relief supplies')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT INTO movement_types (movement_type_name, description) VALUES
    ('IN', 'Stock check-in'),
    ('OUT', 'Stock check-out')
ON DUPLICATE KEY UPDATE description = VALUES(description);

-- =============================================================================
-- 4. SEED NEEDED DATA (idempotent)
-- =============================================================================

-- Predefined admin account. The hash is not overwritten if the account exists.
INSERT INTO users (full_name, email, password_hash, role, is_verified, failed_login_attempts, otp_attempts)
VALUES ('RespONZa Administrator', 'adminresponza@gmail.com', 'scrypt:32768:8:1$k2I0OBoatrYP6Az2$07276b3894db3d49bfcc44f17b98be3d7135db4d2d4f2603967c71185614d33325b47315f6c5135c089f899747413c87283fc2251341bf2b810da7006112eafe', 'admin', 1, 0, 0)
ON DUPLICATE KEY UPDATE id = id;

-- Sample relief camps.
INSERT IGNORE INTO relief_camps (camp_name, location, capacity, is_active) VALUES
    ('Kathmandu Relief Camp', 'Kathmandu', 300, 1),
    ('Lalitpur Relief Camp', 'Lalitpur', 200, 1),
    ('Bhaktapur Relief Camp', 'Bhaktapur', 150, 1);

-- Sample relief inventory (only when the item is missing at that camp).
INSERT IGNORE INTO relief_inventory
    (camp_id, item_name, category, quantity, min_stock, unit, barcode)
SELECT c.id, s.item_name, s.category, s.quantity, s.min_stock, s.unit, s.barcode
FROM relief_camps c
JOIN (
    SELECT 'Kathmandu Relief Camp' AS camp_name, 'Rice' AS item_name, 'Food' AS category,
           120 AS quantity, 20 AS min_stock, 'packets' AS unit, 'RSP-INV-0001' AS barcode
    UNION ALL SELECT 'Kathmandu Relief Camp', 'Drinking Water', 'Water', 80, 25, 'bottles', 'RSP-INV-0002'
    UNION ALL SELECT 'Kathmandu Relief Camp', 'First Aid Kit', 'Medical', 15, 10, 'kits', 'RSP-INV-0003'
    UNION ALL SELECT 'Lalitpur Relief Camp', 'Rice', 'Food', 60, 20, 'packets', 'RSP-INV-0004'
    UNION ALL SELECT 'Lalitpur Relief Camp', 'Blankets', 'Shelter', 8, 15, 'pieces', 'RSP-INV-0005'
    UNION ALL SELECT 'Bhaktapur Relief Camp', 'Drinking Water', 'Water', 40, 20, 'bottles', 'RSP-INV-0006'
) AS s ON s.camp_name = c.camp_name;

-- Record initial stock for inventory rows that have no transaction yet.
INSERT INTO inventory_transactions (item_id, movement_type, quantity, notes)
SELECT i.id, 'IN', i.quantity, 'Initial stock'
FROM relief_inventory i
WHERE NOT EXISTS (
    SELECT 1 FROM inventory_transactions t WHERE t.item_id = i.id
);

-- Sample preparedness guides.
INSERT INTO preparedness_resources
    (title, description, disaster_type, resource_type, content, upload_date, uploaded_by)
SELECT
    'Earthquake Safety Steps',
    'Simple steps to stay safe during and after an earthquake.',
    'Earthquake',
    'Text',
    '## During the shaking\n1. Drop to the floor.\n2. Cover your head and neck.\n3. Hold on to a sturdy object.\n\n## After the shaking\n1. Check for injuries.\n2. Leave the building if it is safe.\n3. Move to an open area.',
    CURDATE(),
    (SELECT id FROM users WHERE role = 'admin' ORDER BY id LIMIT 1)
FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM preparedness_resources WHERE title = 'Earthquake Safety Steps'
);

INSERT INTO preparedness_resources
    (title, description, disaster_type, resource_type, content, upload_date, uploaded_by)
SELECT
    'Flood Preparedness Guide',
    'How to prepare for a flood and stay safe when water rises.',
    'Flood',
    'Text',
    '## Before a flood\n1. Keep important documents in a waterproof bag.\n2. Prepare an emergency kit with food and water.\n3. Know the safe high ground near your home.\n\n## During a flood\n1. Move to higher ground.\n2. Do not walk or drive through moving water.\n3. Follow official warnings.',
    CURDATE(),
    (SELECT id FROM users WHERE role = 'admin' ORDER BY id LIMIT 1)
FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM preparedness_resources WHERE title = 'Flood Preparedness Guide'
);

INSERT INTO preparedness_resources
    (title, description, disaster_type, resource_type, content, upload_date, uploaded_by)
SELECT
    'Fire Safety Basics',
    'Basic fire safety actions for homes and public places.',
    'Fire',
    'Text',
    '## If you see a fire\n1. Raise the alarm and call for help.\n2. Leave the building by the nearest safe exit.\n3. Stay low under smoke.\n4. Do not use elevators.\n\n## If clothes catch fire\n1. Stop, drop, and roll.\n2. Cool the burn with clean water.',
    CURDATE(),
    (SELECT id FROM users WHERE role = 'admin' ORDER BY id LIMIT 1)
FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM preparedness_resources WHERE title = 'Fire Safety Basics'
);

-- Sample active announcement.
INSERT INTO site_announcements (title, message, severity, is_active, created_by)
SELECT
    'Welcome to RespONZa',
    'Report emergencies, track responses, and find preparedness guides in one place.',
    'info',
    1,
    'RespONZa Administrator'
FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM site_announcements WHERE title = 'Welcome to RespONZa'
);

-- Sample emergency reports for the live map. Added only when no report exists.
INSERT INTO emergency_reports
    (reference_id, user_id, emergency_type, severity, description, location,
     latitude, longitude, submitted_at, is_duplicate, duplicate_of, status)
SELECT
    'RSP-2026-DEMO0001',
    (SELECT id FROM users ORDER BY id LIMIT 1),
    'Fire',
    'High',
    'Sample report: smoke visible from a building near the market area.',
    'Kathmandu',
    27.7172000,
    85.3240000,
    NOW(),
    0,
    NULL,
    'Submitted'
FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM emergency_reports WHERE reference_id = 'RSP-2026-DEMO0001'
);

INSERT INTO emergency_reports
    (reference_id, user_id, emergency_type, severity, description, location,
     latitude, longitude, submitted_at, is_duplicate, duplicate_of, status)
SELECT
    'RSP-2026-DEMO0002',
    (SELECT id FROM users ORDER BY id LIMIT 1),
    'Medical Emergency',
    'Critical',
    'Sample report: person needs urgent medical help near the bus park.',
    'Lalitpur',
    27.6644000,
    85.3188000,
    NOW(),
    0,
    NULL,
    'In Progress'
FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM emergency_reports WHERE reference_id = 'RSP-2026-DEMO0002'
);

-- =============================================================================
-- 5. ADD FOREIGN KEYS TO EXISTING TABLES (safe on re-run)
-- =============================================================================

-- Use one collation on every table so foreign keys can connect them.
ALTER TABLE users
    CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

ALTER TABLE notifications
    CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

ALTER TABLE site_announcements
    CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

ALTER TABLE trusted_emergency_contacts
    CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Convert old ENUM columns to VARCHAR so they can reference lookup tables.
ALTER TABLE emergency_reports
    MODIFY COLUMN severity VARCHAR(16) NOT NULL;

ALTER TABLE preparedness_resources
    MODIFY COLUMN resource_type VARCHAR(16) NOT NULL;

DROP PROCEDURE IF EXISTS responza_add_fk;

DELIMITER $$
CREATE PROCEDURE responza_add_fk(
    IN p_table VARCHAR(64),
    IN p_name VARCHAR(64),
    IN p_ddl TEXT
)
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.TABLE_CONSTRAINTS
        WHERE CONSTRAINT_SCHEMA = DATABASE()
          AND TABLE_NAME = p_table
          AND CONSTRAINT_NAME = p_name
          AND CONSTRAINT_TYPE = 'FOREIGN KEY'
    ) THEN
        SET @responza_sql = p_ddl;
        PREPARE responza_stmt FROM @responza_sql;
        EXECUTE responza_stmt;
        DEALLOCATE PREPARE responza_stmt;
    END IF;
END$$
DELIMITER ;

CALL responza_add_fk('users', 'fk_users_role',
    'ALTER TABLE users ADD CONSTRAINT fk_users_role FOREIGN KEY (role) REFERENCES roles (role_name) ON UPDATE CASCADE');
CALL responza_add_fk('users', 'fk_users_theme',
    'ALTER TABLE users ADD CONSTRAINT fk_users_theme FOREIGN KEY (theme_preference) REFERENCES themes (theme_name) ON UPDATE CASCADE');
CALL responza_add_fk('users', 'fk_users_font_scale',
    'ALTER TABLE users ADD CONSTRAINT fk_users_font_scale FOREIGN KEY (font_scale) REFERENCES font_scales (font_scale_name) ON UPDATE CASCADE');

CALL responza_add_fk('trusted_emergency_contacts', 'fk_trusted_contacts_user',
    'ALTER TABLE trusted_emergency_contacts ADD CONSTRAINT fk_trusted_contacts_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE CASCADE');

CALL responza_add_fk('emergency_reports', 'fk_emergency_reports_user',
    'ALTER TABLE emergency_reports ADD CONSTRAINT fk_emergency_reports_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE CASCADE');
CALL responza_add_fk('emergency_reports', 'fk_emergency_reports_type',
    'ALTER TABLE emergency_reports ADD CONSTRAINT fk_emergency_reports_type FOREIGN KEY (emergency_type) REFERENCES emergency_types (emergency_type_name) ON UPDATE CASCADE');
CALL responza_add_fk('emergency_reports', 'fk_emergency_reports_severity',
    'ALTER TABLE emergency_reports ADD CONSTRAINT fk_emergency_reports_severity FOREIGN KEY (severity) REFERENCES severities (severity_name) ON UPDATE CASCADE');
CALL responza_add_fk('emergency_reports', 'fk_emergency_reports_status',
    'ALTER TABLE emergency_reports ADD CONSTRAINT fk_emergency_reports_status FOREIGN KEY (status) REFERENCES report_statuses (status_name) ON UPDATE CASCADE');
CALL responza_add_fk('emergency_reports', 'fk_emergency_reports_duplicate',
    'ALTER TABLE emergency_reports ADD CONSTRAINT fk_emergency_reports_duplicate FOREIGN KEY (duplicate_of) REFERENCES emergency_reports (reference_id) ON DELETE SET NULL ON UPDATE CASCADE');

CALL responza_add_fk('preparedness_resources', 'fk_prep_uploaded_by',
    'ALTER TABLE preparedness_resources ADD CONSTRAINT fk_prep_uploaded_by FOREIGN KEY (uploaded_by) REFERENCES users (id) ON DELETE SET NULL ON UPDATE CASCADE');
CALL responza_add_fk('preparedness_resources', 'fk_prep_disaster_type',
    'ALTER TABLE preparedness_resources ADD CONSTRAINT fk_prep_disaster_type FOREIGN KEY (disaster_type) REFERENCES disaster_types (disaster_type_name) ON UPDATE CASCADE');
CALL responza_add_fk('preparedness_resources', 'fk_prep_resource_type',
    'ALTER TABLE preparedness_resources ADD CONSTRAINT fk_prep_resource_type FOREIGN KEY (resource_type) REFERENCES resource_types (resource_type_name) ON UPDATE CASCADE');

CALL responza_add_fk('site_announcements', 'fk_site_announcements_severity',
    'ALTER TABLE site_announcements ADD CONSTRAINT fk_site_announcements_severity FOREIGN KEY (severity) REFERENCES alert_levels (alert_level_name) ON UPDATE CASCADE');

CALL responza_add_fk('notifications', 'fk_notifications_source',
    'ALTER TABLE notifications ADD CONSTRAINT fk_notifications_source FOREIGN KEY (source) REFERENCES notification_sources (source_name) ON UPDATE CASCADE');
CALL responza_add_fk('notifications', 'fk_notifications_severity',
    'ALTER TABLE notifications ADD CONSTRAINT fk_notifications_severity FOREIGN KEY (severity) REFERENCES alert_levels (alert_level_name) ON UPDATE CASCADE');
CALL responza_add_fk('notifications', 'fk_notifications_delivery',
    'ALTER TABLE notifications ADD CONSTRAINT fk_notifications_delivery FOREIGN KEY (delivery_status) REFERENCES delivery_statuses (status_name) ON UPDATE CASCADE');

DROP PROCEDURE IF EXISTS responza_add_fk;

-- =============================================================================
-- END OF SCRIPT
-- =============================================================================

CREATE TABLE IF NOT EXISTS incidents (
    id INT NOT NULL AUTO_INCREMENT,
    reporter_id INT NULL,
    responder_id INT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'open',
    region VARCHAR(120) NULL,
    incident_date DATE NULL,
    incident_type VARCHAR(80) NULL,
    response_time_sec INT NULL,
    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
