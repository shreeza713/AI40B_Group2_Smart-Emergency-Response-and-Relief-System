"""Per-user notification categories and quiet hours (US 4.2)."""

from datetime import datetime, time, timedelta

from app.utils.db import get_db_connection

CATEGORIES = ("broadcasts", "sos_updates", "chat", "weather")

DEFAULT_PREFERENCES = {
    "broadcasts": True,
    "sos_updates": True,
    "chat": True,
    "weather": True,
    "quiet_hours_enabled": False,
    "quiet_start": "22:00",
    "quiet_end": "07:00",
}


def _as_time(value):
    """Turn 'HH:MM' text, a time, or a MySQL time value into a time object."""
    if isinstance(value, time):
        return value
    if isinstance(value, timedelta):
        return (datetime.min + value).time()
    if isinstance(value, str) and ":" in value:
        try:
            hour, minute = value.split(":")[:2]
            return time(int(hour), int(minute))
        except (TypeError, ValueError):
            return None
    return None


class NotificationPreferenceModel:
    """Store which notification categories a user allows, and quiet hours."""

    DEFAULT_PREFERENCES = DEFAULT_PREFERENCES

    @staticmethod
    def ensure_schema():
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS notification_preferences (
                        user_id INT NOT NULL,
                        broadcasts TINYINT(1) NOT NULL DEFAULT 1,
                        sos_updates TINYINT(1) NOT NULL DEFAULT 1,
                        chat TINYINT(1) NOT NULL DEFAULT 1,
                        weather TINYINT(1) NOT NULL DEFAULT 1,
                        quiet_hours_enabled TINYINT(1) NOT NULL DEFAULT 0,
                        quiet_start TIME NOT NULL DEFAULT '22:00:00',
                        quiet_end TIME NOT NULL DEFAULT '07:00:00',
                        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id),
                        CONSTRAINT fk_notification_preferences_user
                            FOREIGN KEY (user_id) REFERENCES users(id)
                            ON DELETE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    """
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def get(user_id):
        """Return one user's preferences, with defaults when none are saved."""
        preferences = dict(DEFAULT_PREFERENCES)
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT broadcasts, sos_updates, chat, weather,
                           quiet_hours_enabled, quiet_start, quiet_end
                    FROM notification_preferences
                    WHERE user_id = %s
                    """,
                    (user_id,),
                )
                row = cursor.fetchone()
        finally:
            connection.close()

        if row:
            for category in CATEGORIES:
                preferences[category] = bool(row[category])
            preferences["quiet_hours_enabled"] = bool(row["quiet_hours_enabled"])
            start = _as_time(row["quiet_start"])
            end = _as_time(row["quiet_end"])
            preferences["quiet_start"] = start.strftime("%H:%M") if start else "22:00"
            preferences["quiet_end"] = end.strftime("%H:%M") if end else "07:00"
        return preferences

    @staticmethod
    def save(user_id, form):
        """Save the category switches and quiet hours for one user."""
        values = {}
        for category in CATEGORIES:
            values[category] = 1 if form.get(category) else 0

        enabled = 1 if form.get("quiet_hours_enabled") else 0
        start = _as_time(form.get("quiet_start")) or time(22, 0)
        end = _as_time(form.get("quiet_end")) or time(7, 0)

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO notification_preferences (
                        user_id, broadcasts, sos_updates, chat, weather,
                        quiet_hours_enabled, quiet_start, quiet_end
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        broadcasts = VALUES(broadcasts),
                        sos_updates = VALUES(sos_updates),
                        chat = VALUES(chat),
                        weather = VALUES(weather),
                        quiet_hours_enabled = VALUES(quiet_hours_enabled),
                        quiet_start = VALUES(quiet_start),
                        quiet_end = VALUES(quiet_end)
                    """,
                    (
                        user_id,
                        values["broadcasts"],
                        values["sos_updates"],
                        values["chat"],
                        values["weather"],
                        enabled,
                        start,
                        end,
                    ),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return NotificationPreferenceModel.get(user_id)

    @staticmethod
    def in_quiet_hours(preferences, moment=None):
        """True when the current time falls inside the user's quiet hours."""
        if not preferences.get("quiet_hours_enabled"):
            return False
        start = _as_time(preferences.get("quiet_start"))
        end = _as_time(preferences.get("quiet_end"))
        if not start or not end:
            return False
        now = (moment or datetime.now()).time()
        if start == end:
            return False
        if start < end:
            return start <= now < end
        # Quiet hours cross midnight, for example 22:00 to 07:00.
        return now >= start or now < end
