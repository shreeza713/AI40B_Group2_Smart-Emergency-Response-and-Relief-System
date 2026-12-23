-- Safe migration to persist each user's preferred UI language ('en' or 'ne').
ALTER TABLE users
    ADD COLUMN preferred_language VARCHAR(5) NOT NULL DEFAULT 'en';
