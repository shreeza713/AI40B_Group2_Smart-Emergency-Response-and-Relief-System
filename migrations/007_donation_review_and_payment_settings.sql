ALTER TABLE donations
    ADD COLUMN status VARCHAR(16) NOT NULL DEFAULT 'pending';

ALTER TABLE donations
    ADD COLUMN verified_amount DECIMAL(12, 2) NULL;

ALTER TABLE donations
    ADD COLUMN verified_item_name VARCHAR(160) NULL;

ALTER TABLE donations
    ADD COLUMN verified_quantity INT NULL;

ALTER TABLE donations
    ADD COLUMN review_note VARCHAR(255) NULL;

ALTER TABLE donations
    ADD COLUMN reviewed_by INT NULL;

ALTER TABLE donations
    ADD COLUMN reviewed_at TIMESTAMP NULL DEFAULT NULL;

ALTER TABLE donations
    ADD KEY idx_donations_status (status, created_at);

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

INSERT IGNORE INTO donation_payment_settings (id) VALUES (1);
