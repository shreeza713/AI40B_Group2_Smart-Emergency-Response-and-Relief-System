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
    KEY ix_notifications_inbox (user_id, is_read, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
