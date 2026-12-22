CREATE TABLE IF NOT EXISTS volunteer_profiles (
    user_id INT NOT NULL,
    availability TINYINT(1) NOT NULL DEFAULT 0,
    location VARCHAR(255) NOT NULL,
    latitude DECIMAL(10, 7) NULL,
    longitude DECIMAL(10, 7) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    CONSTRAINT fk_volunteer_profile_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS volunteer_profile_skills (
    user_id INT NOT NULL,
    skill VARCHAR(100) NOT NULL,
    PRIMARY KEY (user_id, skill),
    KEY ix_volunteer_profile_skills_skill (skill),
    CONSTRAINT fk_volunteer_profile_skills_profile
        FOREIGN KEY (user_id)
        REFERENCES volunteer_profiles(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
