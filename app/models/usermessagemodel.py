"""User-to-admin message storage in MySQL (responza_db.user_messages)."""

from app.utils.db import get_db_connection


class UserMessageModel:
    """Store direct messages that users send to the administrator."""

    MAX_MESSAGE_LENGTH = 2000

    @staticmethod
    def ensure_schema():
        """Create the user_messages table when it does not exist."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS user_messages (
                        id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                        user_id INT NOT NULL,
                        sender_role VARCHAR(16) NOT NULL DEFAULT 'user',
                        body TEXT NOT NULL,
                        is_read TINYINT(1) NOT NULL DEFAULT 0,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        KEY idx_user_messages_user (user_id, created_at),
                        KEY idx_user_messages_unread (sender_role, is_read),
                        CONSTRAINT fk_user_messages_user
                            FOREIGN KEY (user_id) REFERENCES users (id)
                            ON DELETE CASCADE ON UPDATE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                      COLLATE=utf8mb4_unicode_ci
                    """
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def validate_body(body) -> tuple[bool, str, str]:
        """Return (ok, cleaned_body, error)."""
        cleaned = (body or "").strip()
        if not cleaned:
            return False, "", "Write a message before sending."
        if len(cleaned) > UserMessageModel.MAX_MESSAGE_LENGTH:
            return (
                False,
                "",
                f"Messages must be {UserMessageModel.MAX_MESSAGE_LENGTH} characters or fewer.",
            )
        return True, cleaned, ""

    @staticmethod
    def _format_row(row) -> dict:
        message = dict(row)
        created_at = message.get("created_at")
        message["sent_at"] = (
            created_at.strftime("%Y-%m-%d %H:%M")
            if created_at and hasattr(created_at, "strftime")
            else str(created_at or "")
        )
        message["is_read"] = bool(message.get("is_read"))
        return message

    @staticmethod
    def create(user_id: int, body: str, sender_role: str = "user") -> dict:
        """Insert one message row and return it."""
        role = "admin" if sender_role == "admin" else "user"
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO user_messages (user_id, sender_role, body)
                    VALUES (%s, %s, %s)
                    """,
                    (user_id, role, body),
                )
                message_id = cursor.lastrowid
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return {"id": message_id, "user_id": user_id, "sender_role": role, "body": body}

    @staticmethod
    def list_for_user(user_id: int) -> list:
        """Return every message between this user and the administrator, oldest first."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, user_id, sender_role, body, is_read, created_at
                    FROM user_messages
                    WHERE user_id = %s
                    ORDER BY created_at ASC, id ASC
                    """,
                    (user_id,),
                )
                rows = list(cursor.fetchall() or [])
        finally:
            connection.close()
        return [UserMessageModel._format_row(row) for row in rows]

    @staticmethod
    def list_conversations_for_admin() -> list:
        """Return one conversation per user, newest activity first."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT m.id, m.user_id, m.sender_role, m.body, m.is_read,
                           m.created_at, u.full_name, u.email
                    FROM user_messages m
                    LEFT JOIN users u ON u.id = m.user_id
                    ORDER BY m.created_at ASC, m.id ASC
                    """
                )
                rows = list(cursor.fetchall() or [])
        finally:
            connection.close()

        conversations = {}
        for row in rows:
            message = UserMessageModel._format_row(row)
            user_id = message["user_id"]
            conversation = conversations.get(user_id)
            if conversation is None:
                conversation = {
                    "user_id": user_id,
                    "user_name": message.get("full_name") or f"User #{user_id}",
                    "user_email": message.get("email") or "",
                    "messages": [],
                    "unread_count": 0,
                    "last_at": "",
                }
                conversations[user_id] = conversation
            conversation["messages"].append(message)
            conversation["last_at"] = message["sent_at"]
            if message["sender_role"] == "user" and not message["is_read"]:
                conversation["unread_count"] += 1

        return sorted(
            conversations.values(),
            key=lambda item: item["messages"][-1]["id"] if item["messages"] else 0,
            reverse=True,
        )

    @staticmethod
    def mark_admin_messages_read(user_id: int) -> int:
        """Mark administrator replies as read for this user."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                updated = cursor.execute(
                    """
                    UPDATE user_messages
                    SET is_read = 1
                    WHERE user_id = %s AND sender_role = 'admin' AND is_read = 0
                    """,
                    (user_id,),
                )
            connection.commit()
            return updated
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def mark_user_messages_read(user_id: int = None) -> int:
        """Mark user messages as read by the administrator."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                if user_id is None:
                    updated = cursor.execute(
                        """
                        UPDATE user_messages
                        SET is_read = 1
                        WHERE sender_role = 'user' AND is_read = 0
                        """
                    )
                else:
                    updated = cursor.execute(
                        """
                        UPDATE user_messages
                        SET is_read = 1
                        WHERE user_id = %s AND sender_role = 'user' AND is_read = 0
                        """,
                        (user_id,),
                    )
            connection.commit()
            return updated
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def unread_for_user(user_id: int) -> int:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS unread_count
                    FROM user_messages
                    WHERE user_id = %s AND sender_role = 'admin' AND is_read = 0
                    """,
                    (user_id,),
                )
                row = cursor.fetchone() or {}
                return int(row.get("unread_count") or 0)
        finally:
            connection.close()

    @staticmethod
    def unread_for_admin() -> int:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS unread_count
                    FROM user_messages
                    WHERE sender_role = 'user' AND is_read = 0
                    """
                )
                row = cursor.fetchone() or {}
                return int(row.get("unread_count") or 0)
        finally:
            connection.close()
