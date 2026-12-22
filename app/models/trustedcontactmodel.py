"""Database model for a user's trusted emergency contacts."""

from app.utils.db import get_db_connection


class TrustedContactModel:
    """Persist trusted emergency contacts with per-user ownership."""

    @staticmethod
    def ensure_schema():
        """Create the trusted emergency contacts table when it does not exist."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS trusted_emergency_contacts (
                        id INT NOT NULL AUTO_INCREMENT,
                        user_id INT NOT NULL,
                        name VARCHAR(100) NOT NULL,
                        phone VARCHAR(32) NOT NULL,
                        relationship VARCHAR(60) NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        KEY ix_trusted_contacts_user_created (user_id, created_at, id),
                        CONSTRAINT fk_trusted_contacts_user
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
    def _clean_contact(
        name: str,
        phone: str,
        relationship: str,
    ) -> tuple[str, str, str]:
        if not all(
            isinstance(value, str) for value in (name, phone, relationship)
        ):
            raise ValueError("Name, phone, and relationship must be text.")

        clean_name = name.strip()
        clean_phone = phone.strip()
        clean_relationship = relationship.strip()

        if not clean_name or not clean_phone or not clean_relationship:
            raise ValueError("Name, phone, and relationship are required.")
        if len(clean_name) > 100:
            raise ValueError("Name must be 100 characters or fewer.")
        if len(clean_phone) > 32:
            raise ValueError("Phone must be 32 characters or fewer.")
        if len(clean_relationship) > 60:
            raise ValueError("Relationship must be 60 characters or fewer.")

        return clean_name, clean_phone, clean_relationship

    @staticmethod
    def list_for_user(user_id: int) -> list:
        """Return one user's contacts, newest first."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, name, phone, relationship,
                           created_at, updated_at
                    FROM trusted_emergency_contacts
                    WHERE user_id = %s
                    ORDER BY created_at DESC, id DESC
                    """,
                    (user_id,),
                )
                return list(cursor.fetchall())
        finally:
            connection.close()

    @staticmethod
    def create(
        user_id: int,
        name: str,
        phone: str,
        relationship: str,
    ) -> int:
        """Create a contact for a user and return its database ID."""
        clean_name, clean_phone, clean_relationship = (
            TrustedContactModel._clean_contact(name, phone, relationship)
        )
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO trusted_emergency_contacts
                        (user_id, name, phone, relationship)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (user_id, clean_name, clean_phone, clean_relationship),
                )
                contact_id = cursor.lastrowid
            connection.commit()
            return contact_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def update(
        contact_id: int,
        user_id: int,
        name: str,
        phone: str,
        relationship: str,
    ) -> bool:
        """Update a contact only when it belongs to the given user."""
        clean_name, clean_phone, clean_relationship = (
            TrustedContactModel._clean_contact(name, phone, relationship)
        )
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                updated = cursor.execute(
                    """
                    UPDATE trusted_emergency_contacts
                    SET name = %s, phone = %s, relationship = %s
                    WHERE id = %s AND user_id = %s
                    """,
                    (
                        clean_name,
                        clean_phone,
                        clean_relationship,
                        contact_id,
                        user_id,
                    ),
                )
                if updated == 0:
                    cursor.execute(
                        """
                        SELECT id
                        FROM trusted_emergency_contacts
                        WHERE id = %s AND user_id = %s
                        """,
                        (contact_id, user_id),
                    )
                    updated = cursor.fetchone() is not None
            connection.commit()
            return bool(updated)
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def delete(contact_id: int, user_id: int) -> bool:
        """Delete a contact only when it belongs to the given user."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                deleted = cursor.execute(
                    """
                    DELETE FROM trusted_emergency_contacts
                    WHERE id = %s AND user_id = %s
                    """,
                    (contact_id, user_id),
                )
            connection.commit()
            return deleted > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
