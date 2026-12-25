ALTER TABLE relief_camps
    ADD COLUMN latitude DECIMAL(10, 7) NULL;

ALTER TABLE relief_camps
    ADD COLUMN longitude DECIMAL(10, 7) NULL;

ALTER TABLE relief_camps
    ADD COLUMN manager_user_id INT NULL;

ALTER TABLE relief_camps
    ADD UNIQUE KEY uq_relief_camps_manager (manager_user_id);

CREATE TABLE IF NOT EXISTS shelter_occupants (
    id INT NOT NULL AUTO_INCREMENT,
    shelter_id INT NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    phone VARCHAR(20) NULL,
    people_count INT NOT NULL DEFAULT 1,
    status VARCHAR(12) NOT NULL DEFAULT 'inside',
    registered_by INT NULL,
    registered_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    left_at DATETIME NULL,
    PRIMARY KEY (id),
    KEY idx_shelter_occupants_shelter_status (shelter_id, status),
    KEY idx_shelter_occupants_registered_by (registered_by),
    CONSTRAINT fk_shelter_occupants_shelter
        FOREIGN KEY (shelter_id) REFERENCES relief_camps (id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_shelter_occupants_user
        FOREIGN KEY (registered_by) REFERENCES users (id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

UPDATE relief_camps
SET latitude = 27.7172, longitude = 85.3240
WHERE camp_name = 'Kathmandu Relief Camp'
  AND (latitude IS NULL OR longitude IS NULL);

UPDATE relief_camps
SET latitude = 27.6678, longitude = 85.3192
WHERE camp_name = 'Lalitpur Relief Camp'
  AND (latitude IS NULL OR longitude IS NULL);

UPDATE relief_camps
SET latitude = 27.6722, longitude = 85.4281
WHERE camp_name = 'Bhaktapur Relief Camp'
  AND (latitude IS NULL OR longitude IS NULL);
