"""Site-wide announcement model for admin broadcasts (responza_db.site_announcements)."""

from app.utils.db import get_db_connection

SEVERITY_CHOICES = ("info", "warning", "critical")


class AnnouncementModel:
    """Store and read announcements that the Admin shows on every page."""

    @staticmethod
    def ensure_schema():
        """Create the site_announcements table when it does not exist."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS site_announcements (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        title VARCHAR(160) NOT NULL,
                        message TEXT NOT NULL,
                        severity VARCHAR(16) NOT NULL DEFAULT 'info',
                        is_active TINYINT(1) NOT NULL DEFAULT 1,
                        created_by VARCHAR(160) NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP
                    )
                    """
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def validate(title: str, message: str, severity: str):
        """Check announcement input and return (ok, cleaned, error)."""
        clean_title = (title or "").strip()
        clean_message = (message or "").strip()
        clean_severity = (severity or "info").strip().lower()

        if len(clean_title) < 3 or len(clean_title) > 160:
            return False, None, "Title must be between 3 and 160 characters."
        if len(clean_message) < 5 or len(clean_message) > 2000:
            return False, None, "Message must be between 5 and 2000 characters."
        if clean_severity not in SEVERITY_CHOICES:
            clean_severity = "info"
        return (
            True,
            {
                "title": clean_title,
                "message": clean_message,
                "severity": clean_severity,
            },
            None,
        )

    @staticmethod
    def list_all() -> list:
        """Return all announcements, newest first."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, title, message, severity, is_active, created_by,
                           created_at, updated_at
                    FROM site_announcements
                    ORDER BY is_active DESC, created_at DESC, id DESC
                    """
                )
                return list(cursor.fetchall())
        finally:
            connection.close()

    @staticmethod
    def get_active() -> list:
        """Return active announcements for the site-wide banner."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, title, message, severity, created_at
                    FROM site_announcements
                    WHERE is_active = 1
                    ORDER BY FIELD(severity, 'critical', 'warning', 'info'),
                             created_at DESC, id DESC
                    LIMIT 5
                    """
                )
                return list(cursor.fetchall())
        finally:
            connection.close()

    @staticmethod
    def create(title: str, message: str, severity: str, created_by: str = "") -> int:
        """Add a new active announcement."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO site_announcements (title, message, severity, is_active, created_by)
                    VALUES (%s, %s, %s, 1, %s)
                    """,
                    (title, message, severity, created_by or None),
                )
                new_id = cursor.lastrowid
            connection.commit()
            return new_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def set_active(announcement_id: int, active: bool) -> bool:
        """Show or hide one announcement."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                affected = cursor.execute(
                    "UPDATE site_announcements SET is_active = %s WHERE id = %s",
                    (1 if active else 0, announcement_id),
                )
            connection.commit()
            return affected > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def delete(announcement_id: int) -> bool:
        """Delete one announcement."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                affected = cursor.execute(
                    "DELETE FROM site_announcements WHERE id = %s",
                    (announcement_id,),
                )
            connection.commit()
            return affected > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
