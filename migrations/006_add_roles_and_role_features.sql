INSERT INTO roles (role_name, description) VALUES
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

ALTER TABLE relief_camps ADD COLUMN occupancy INT NOT NULL DEFAULT 0;

ALTER TABLE relief_camps ADD COLUMN camp_status VARCHAR(20) NOT NULL DEFAULT 'Open';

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
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_donations_receipt_no (receipt_no),
    KEY idx_donations_user (user_id),
    CONSTRAINT fk_donations_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE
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
