-- Replace the removed high-contrast theme with the new ocean theme.
INSERT INTO themes (theme_name, description) VALUES
    ('ocean', 'Ocean appearance')
ON DUPLICATE KEY UPDATE description = VALUES(description);

UPDATE users SET theme_preference = 'light' WHERE theme_preference = 'high-contrast';

DELETE FROM themes WHERE theme_name = 'high-contrast';
