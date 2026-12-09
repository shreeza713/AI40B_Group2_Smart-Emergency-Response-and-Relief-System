
"""User model for RespONZa authentication."""

from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash, check_password_hash

from app.models.base_model import BaseModel
from app.utils.db import get_db_connection


class User(BaseModel):
    """Handles user registration and authentication."""

    @property
    def table(self):
        return "users"

    @staticmethod
    def hash_password(password):
        """Convert a plain password into a secure hash."""
        return generate_password_hash(password)

    @staticmethod
    def verify_password(password, password_hash):
        """Check whether the entered password matches the stored hash."""
        return check_password_hash(password_hash, password)

    @staticmethod
    def validate_password(password):
        """Check the password requirements."""
        if len(password) < 7:
            return False, "Password must contain at least 7 characters."

        if not any(char.isupper() for char in password):
            return False, "Password must contain at least one uppercase letter."

        if not any(not char.isalnum() for char in password):
            return False, "Password must contain at least one special character."

        return True, None

    @staticmethod
    def find_by_identity(identity):
        """Find a user using email or phone number."""
        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT *
                    FROM users
                    WHERE email = %s OR phone = %s
                    LIMIT 1
                    """,
                    (identity, identity),
                )
                return cursor.fetchone()
        finally:
            connection.close()

    @staticmethod
    def find_by_id(user_id):
        """Find a user using their database ID."""
        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM users WHERE id = %s LIMIT 1",
                    (user_id,),
                )
                return cursor.fetchone()
        finally:
            connection.close()

    @staticmethod
    def create(full_name, email, phone, password):
        """Create a new user with a securely hashed password."""
        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (
                        full_name,
                        email,
                        phone,
                        password_hash
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        full_name,
                        email or None,
                        phone or None,
                        User.hash_password(password),
                    ),
                )

                user_id = cursor.lastrowid

            connection.commit()
            return user_id

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    @staticmethod
    def record_failed_login(user_id):
        """Increase failed login attempts and lock after five failures."""
        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT failed_login_attempts
                    FROM users
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    (user_id,),
                )

                user = cursor.fetchone()

                if not user:
                    return

                attempts = (user["failed_login_attempts"] or 0) + 1

                if attempts >= 5:
                    cursor.execute(
                        """
                        UPDATE users
                        SET failed_login_attempts = 0,
                            locked_until = %s
                        WHERE id = %s
                        """,
                        (datetime.now() + timedelta(minutes=15), user_id),
                    )
                else:
                    cursor.execute(
                        """
                        UPDATE users
                        SET failed_login_attempts = %s
                        WHERE id = %s
                        """,
                        (attempts, user_id),
                    )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    @staticmethod
    def reset_failed_logins(user_id):
        """Reset failed login attempts after successful login."""
        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET failed_login_attempts = 0,
                        locked_until = NULL
                    WHERE id = %s
                    """,
                    (user_id,),
                )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()
