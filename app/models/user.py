"""User model for RespONZa authentication."""

import re
from datetime import datetime, timedelta
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

from app.models.base_model import BaseModel
from app.utils.db import get_db_connection

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")


class User(BaseModel):
    """Handles user registration, OTP verification, authentication, profile, and settings."""

    @property
    def table(self):
        return "users"

    @staticmethod
    def ensure_schema():
        """Create the users table and upgrade the legacy schema if needed."""
        schema_path = (
            Path(__file__).resolve().parents[2] / "database" / "users.sql"
        )
        schema = schema_path.read_text(encoding="utf-8")

        additions = {
            "full_name": "VARCHAR(120) NOT NULL DEFAULT ''",
            "phone": "VARCHAR(20) NULL",
            "department": "VARCHAR(100) NULL",
            "password_hash": "VARCHAR(255) NOT NULL DEFAULT ''",
            "role": "VARCHAR(20) NOT NULL DEFAULT 'user'",
            "theme_preference": "VARCHAR(20) NOT NULL DEFAULT 'light'",
            "email_alerts": "TINYINT(1) NOT NULL DEFAULT 1",
            "sms_alerts": "TINYINT(1) NOT NULL DEFAULT 0",
            "font_scale": "VARCHAR(10) NOT NULL DEFAULT 'normal'",
            "reduce_motion": "TINYINT(1) NOT NULL DEFAULT 0",
            "profile_photo": "VARCHAR(255) NULL",
            "is_verified": "TINYINT(1) NOT NULL DEFAULT 0",
            "failed_login_attempts": "INT NOT NULL DEFAULT 0",
            "locked_until": "DATETIME NULL",
            "otp_hash": "VARCHAR(255) NULL",
            "otp_purpose": "VARCHAR(32) NULL",
            "otp_expires_at": "DATETIME NULL",
            "otp_attempts": "INT NOT NULL DEFAULT 0",
            "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
            "updated_at": (
                "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP "
                "ON UPDATE CURRENT_TIMESTAMP"
            ),
        }

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(schema)
                cursor.execute("SHOW COLUMNS FROM users")
                columns = {
                    list(row.values())[0] for row in cursor.fetchall()
                }

                # Rename columns created by the old Yusna database setup.
                if "full_name" not in columns and "name" in columns:
                    cursor.execute(
                        "ALTER TABLE users CHANGE COLUMN name "
                        "full_name VARCHAR(120) NOT NULL"
                    )
                if "password_hash" not in columns and "password" in columns:
                    cursor.execute(
                        "ALTER TABLE users CHANGE COLUMN password "
                        "password_hash VARCHAR(255) NOT NULL"
                    )

                for column, definition in additions.items():
                    if column not in columns:
                        cursor.execute(
                            f"ALTER TABLE users ADD COLUMN {column} {definition}"
                        )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def get_initials(full_name: str) -> str:
        """Return up to two uppercase initials for the user's avatar."""
        parts = [p[0].upper() for p in (full_name or "").strip().split() if p]
        return "".join(parts[:2]) or "U"

    @staticmethod
    def hash_password(password: str) -> str:
        """Convert a plain password into a secure Werkzeug hash."""
        return generate_password_hash(password)

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Check whether the entered password matches the stored hash."""
        if not password or not password_hash:
            return False
        return check_password_hash(password_hash, password)

    @staticmethod
    def normalize_email(email: str) -> str:
        """Trim and lowercase an email address."""
        return (email or "").strip().lower()

    @staticmethod
    def normalize_phone(phone: str) -> str:
        """Strip whitespace and hyphens from a phone number."""
        cleaned = (phone or "").strip()
        return cleaned.replace(" ", "").replace("-", "")

    @staticmethod
    def validate_email(email: str):
        """Validate email format."""
        cleaned = User.normalize_email(email)
        if not cleaned:
            return False, "Please enter your email address."
        if len(cleaned) > 255 or not _EMAIL_RE.match(cleaned):
            return False, "Please enter a valid email address."
        return True, None

    @staticmethod
    def validate_phone(phone: str):
        """Validate phone number format (7 to 15 digits, optional leading +)."""
        cleaned = User.normalize_phone(phone)
        if not cleaned:
            return False, "Please enter your phone number."
        if len(cleaned) > 20 or not _PHONE_RE.match(cleaned):
            return False, "Please enter a valid phone number (7-15 digits)."
        return True, None

    @staticmethod
    def validate_password(password: str):
        """Check the password requirements."""
        if not password or len(password) < 7:
            return False, "Password must contain at least 7 characters."

        if not any(char.isupper() for char in password):
            return False, "Password must contain at least one uppercase letter."

        if not any(not char.isalnum() for char in password):
            return False, "Password must contain at least one special character."

        return True, None

    @staticmethod
    def find_by_identity(identity: str):
        """Find a user using email or phone number."""
        cleaned = (identity or "").strip()
        if not cleaned:
            return None

        cleaned_email = cleaned.lower()
        cleaned_phone = User.normalize_phone(cleaned)
        # Also try a local 10-digit number when the user types +977 / 977.
        phone_candidates = [cleaned_phone]
        for prefix in ("+977", "977"):
            if cleaned_phone.startswith(prefix):
                local = cleaned_phone[len(prefix):]
                if local and local not in phone_candidates:
                    phone_candidates.append(local)
        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                for candidate in phone_candidates:
                    cursor.execute(
                        """
                        SELECT *
                        FROM users
                        WHERE (email IS NOT NULL AND LOWER(TRIM(email)) = %s)
                           OR (phone IS NOT NULL AND REPLACE(REPLACE(TRIM(phone), ' ', ''), '-', '') = %s)
                        LIMIT 1
                        """,
                        (cleaned_email, candidate),
                    )
                    row = cursor.fetchone()
                    if row:
                        return row
                return None
        finally:
            connection.close()

    @staticmethod
    def find_by_email(email: str):
        """Find a user by normalized email address."""
        cleaned = User.normalize_email(email)
        if not cleaned:
            return None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT *
                    FROM users
                    WHERE email IS NOT NULL AND LOWER(TRIM(email)) = %s
                    LIMIT 1
                    """,
                    (cleaned,),
                )
                return cursor.fetchone()
        finally:
            connection.close()

    @staticmethod
    def find_by_phone(phone: str):
        """Find a user by normalized phone number."""
        cleaned = User.normalize_phone(phone)
        if not cleaned:
            return None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT *
                    FROM users
                    WHERE phone IS NOT NULL
                      AND REPLACE(REPLACE(TRIM(phone), ' ', ''), '-', '') = %s
                    LIMIT 1
                    """,
                    (cleaned,),
                )
                return cursor.fetchone()
        finally:
            connection.close()

    @staticmethod
    def find_by_id(user_id):
        """Find a user using their database ID."""
        if not user_id:
            return None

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
    def create(
        full_name: str,
        email: str,
        phone: str,
        password: str,
        role: str = "user",
        is_verified: int = 0,
    ) -> int:
        """Create a new user with a securely hashed password."""
        # Public registration must only ever create regular 'user' accounts.
        safe_role = "admin" if role == "admin" else "user"
        clean_name = (full_name or "").strip()
        clean_email = User.normalize_email(email) or None
        clean_phone = User.normalize_phone(phone) or None
        password_hash = User.hash_password(password)

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (
                        full_name,
                        email,
                        phone,
                        password_hash,
                        role,
                        is_verified,
                        failed_login_attempts,
                        otp_attempts
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, 0, 0)
                    """,
                    (
                        clean_name,
                        clean_email,
                        clean_phone,
                        password_hash,
                        safe_role,
                        1 if is_verified else 0,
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
    def update_profile(
        user_id: int,
        full_name: str,
        phone: str,
        department: str = "",
    ) -> None:
        """Update a user's profile details."""
        clean_name = (full_name or "").strip()
        clean_phone = User.normalize_phone(phone) or None
        clean_department = (department or "").strip() or None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET full_name = %s,
                        phone = %s,
                        department = %s
                    WHERE id = %s
                    """,
                    (clean_name, clean_phone, clean_department, user_id),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    ALLOWED_THEMES = {"light", "dark", "system", "ocean", "warm"}
    ALLOWED_FONT_SCALES = {"normal", "large"}

    @staticmethod
    def update_settings(
        user_id: int,
        theme_preference: str = "light",
        email_alerts: bool = True,
        sms_alerts: bool = False,
        font_scale: str = "normal",
        reduce_motion: bool = False,
    ) -> None:
        """Update a user's account preferences."""
        safe_theme = (
            theme_preference
            if theme_preference in User.ALLOWED_THEMES
            else "light"
        )
        safe_font = (
            font_scale
            if font_scale in User.ALLOWED_FONT_SCALES
            else "normal"
        )

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET theme_preference = %s,
                        email_alerts = %s,
                        sms_alerts = %s,
                        font_scale = %s,
                        reduce_motion = %s
                    WHERE id = %s
                    """,
                    (
                        safe_theme,
                        1 if email_alerts else 0,
                        1 if sms_alerts else 0,
                        safe_font,
                        1 if reduce_motion else 0,
                        user_id,
                    ),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def update_profile_photo(user_id: int, filename) -> None:
        """Save or clear the user's profile photo filename."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE users SET profile_photo = %s WHERE id = %s",
                    (filename or None, user_id),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def update_password(user_id: int, new_password: str) -> bool:
        """Store a new password hash and clear failed-login counters."""
        if not user_id or not new_password:
            return False
        password_hash = User.hash_password(new_password)
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s,
                        failed_login_attempts = 0,
                        locked_until = NULL
                    WHERE id = %s
                    """,
                    (password_hash, user_id),
                )
            connection.commit()
            return True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def set_otp(
        user_id: int,
        otp_code: str,
        purpose: str = "verify",
        expires_minutes: int = 10,
    ) -> None:
        """Store a hashed OTP with expiration and reset attempt counter."""
        safe_purpose = "reset" if purpose == "reset" else "verify"
        otp_hash = generate_password_hash(otp_code)
        expires_at = datetime.now() + timedelta(minutes=expires_minutes)

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET otp_hash = %s,
                        otp_purpose = %s,
                        otp_expires_at = %s,
                        otp_attempts = 0
                    WHERE id = %s
                    """,
                    (otp_hash, safe_purpose, expires_at, user_id),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def verify_otp(user_id: int, otp_code: str, purpose: str = "verify"):
        """Validate an OTP against the stored hash and activate if valid."""
        safe_purpose = "reset" if purpose == "reset" else "verify"
        cleaned_code = (otp_code or "").strip()

        if not cleaned_code:
            return False, "Please enter the 6-digit OTP code."

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, is_verified, otp_hash, otp_purpose, otp_expires_at, otp_attempts
                    FROM users
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    (user_id,),
                )
                user = cursor.fetchone()

                if not user:
                    return False, "Account not found."

                if safe_purpose == "verify" and user.get("is_verified"):
                    return True, "Your account is already verified."

                if not user.get("otp_hash") or user.get("otp_purpose") != safe_purpose:
                    return False, "No active OTP found. Please request a new OTP."

                expires_at = user.get("otp_expires_at")
                if not expires_at or expires_at < datetime.now():
                    return False, "This OTP has expired. Please request a new OTP."

                attempts = user.get("otp_attempts") or 0
                if attempts >= 5:
                    return False, "Too many invalid OTP attempts. Please request a new OTP."

                if not check_password_hash(user["otp_hash"], cleaned_code):
                    next_attempts = attempts + 1
                    if next_attempts >= 5:
                        cursor.execute(
                            """
                            UPDATE users
                            SET otp_attempts = %s,
                                otp_hash = NULL,
                                otp_purpose = NULL,
                                otp_expires_at = NULL
                            WHERE id = %s
                            """,
                            (next_attempts, user_id),
                        )
                        connection.commit()
                        return False, "Too many invalid OTP attempts. Please request a new OTP."

                    cursor.execute(
                        "UPDATE users SET otp_attempts = %s WHERE id = %s",
                        (next_attempts, user_id),
                    )
                    connection.commit()
                    return False, "Invalid OTP code. Please check and try again."

                # OTP matched: activate account (for verify) and clear OTP fields.
                if safe_purpose == "verify":
                    cursor.execute(
                        """
                        UPDATE users
                        SET is_verified = 1,
                            otp_hash = NULL,
                            otp_purpose = NULL,
                            otp_expires_at = NULL,
                            otp_attempts = 0
                        WHERE id = %s
                        """,
                        (user_id,),
                    )
                else:
                    cursor.execute(
                        """
                        UPDATE users
                        SET otp_hash = NULL,
                            otp_purpose = NULL,
                            otp_expires_at = NULL,
                            otp_attempts = 0
                        WHERE id = %s
                        """,
                        (user_id,),
                    )

            connection.commit()
            return True, "Account verified successfully."
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def ensure_admin_account(
        email: str,
        full_name: str = "RespONZa Administrator",
        password: str = "",
        password_hash: str = "",
    ):
        """Ensure the predefined administrator exists when env credentials are provided."""
        clean_email = User.normalize_email(email)
        if not clean_email:
            return None

        existing = User.find_by_email(clean_email)
        if existing:
            return existing

        resolved_hash = password_hash or (
            User.hash_password(password) if password else ""
        )
        if not resolved_hash:
            return None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (
                        full_name,
                        email,
                        password_hash,
                        role,
                        is_verified,
                        failed_login_attempts,
                        otp_attempts
                    )
                    VALUES (%s, %s, %s, 'admin', 1, 0, 0)
                    """,
                    (full_name, clean_email, resolved_hash),
                )
            connection.commit()
            return User.find_by_email(clean_email)
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def record_failed_login(user_id: int) -> None:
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
    def reset_failed_logins(user_id: int) -> None:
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

    @staticmethod
    def get_preferred_language(user_id: int) -> str | None:
        """Read the user's saved language preference from MySQL when available."""
        if not user_id:
            return None
        try:
            connection = get_db_connection()
        except Exception:
            return None
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT preferred_language FROM users WHERE id = %s LIMIT 1",
                    (user_id,),
                )
                row = cursor.fetchone()
                if row and row.get("preferred_language") in ("en", "ne"):
                    return row["preferred_language"]
                return None
        except Exception:
            return None
    def get_initials(full_name: str) -> str:
        parts = [p[0].upper() for p in (full_name or "").strip().split() if p]
        return "".join(parts[:2]) or "U"

    @staticmethod
    def update_profile(user_id: int, full_name: str, phone: str, department: str = "") -> None:
        clean_name = (full_name or "").strip()
        clean_phone = User.normalize_phone(phone) or None
        clean_department = (department or "").strip() or None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET full_name = %s,
                        phone = %s,
                        department = %s
                    WHERE id = %s
                    """,
                    (clean_name, clean_phone, clean_department, user_id),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    # ------------------------------------------------------------------
    # Admin account controls (used only by admin-only routes)
    # ------------------------------------------------------------------
    @staticmethod
    def admin_list(search: str = "", status: str = "all") -> list:
        """List user accounts for the Admin User Management page."""
        where_clauses = []
        params = []

        clean_search = (search or "").strip()
        if clean_search:
            like = f"%{clean_search}%"
            where_clauses.append(
                "(full_name LIKE %s OR email LIKE %s OR COALESCE(phone, '') LIKE %s)"
            )
            params.extend([like, like, like])

        clean_status = (status or "all").strip().lower()
        if clean_status == "verified":
            where_clauses.append("is_verified = 1")
        elif clean_status == "pending":
            where_clauses.append("is_verified = 0")
        elif clean_status == "locked":
            where_clauses.append("locked_until IS NOT NULL AND locked_until > NOW()")
        elif clean_status == "admin":
            where_clauses.append("role = 'admin'")

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        sql = f"""
            SELECT id, full_name, email, phone, department, role, is_verified,
                   failed_login_attempts, locked_until, created_at,
                   (SELECT COUNT(*) FROM emergency_reports er
                    WHERE er.user_id = users.id) AS report_count,
                   (SELECT COUNT(*) FROM trusted_emergency_contacts tec
                    WHERE tec.user_id = users.id) AS trusted_contact_count
            FROM users
            {where_sql}
            ORDER BY created_at DESC, id DESC
        """

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                return list(cursor.fetchall())
        finally:
            connection.close()

    @staticmethod
    def admin_get_counts() -> dict:
        """Return account totals for the Admin Dashboard."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS total_users,
                           COALESCE(SUM(is_verified = 1), 0) AS verified_users,
                           COALESCE(SUM(is_verified = 0), 0) AS pending_users,
                           COALESCE(SUM(locked_until IS NOT NULL AND locked_until > NOW()), 0) AS locked_users
                    FROM users
                    """
                )
                row = cursor.fetchone() or {}
                return {
                    "total_users": int(row.get("total_users") or 0),
                    "verified_users": int(row.get("verified_users") or 0),
                    "pending_users": int(row.get("pending_users") or 0),
                    "locked_users": int(row.get("locked_users") or 0),
                }
        finally:
            connection.close()

    @staticmethod
    def admin_set_verified(user_id: int, verified: bool) -> bool:
        """Verify or unverify a regular user account."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                affected = cursor.execute(
                    "UPDATE users SET is_verified = %s WHERE id = %s AND role != 'admin'",
                    (1 if verified else 0, user_id),
                )
            connection.commit()
            return affected > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def update_preferred_language(user_id: int, lang: str) -> bool:
        """Persist the user's preferred language ('en' or 'ne') to MySQL when supported."""
        if not user_id:
            return False
        safe_lang = "ne" if (lang or "").strip().lower() == "ne" else "en"
        try:
            connection = get_db_connection()
        except Exception:
            return False
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE users SET preferred_language = %s WHERE id = %s",
                    (safe_lang, user_id),
                )
            connection.commit()
            return True
        except Exception:
            try:
                connection.rollback()
            except Exception:
                pass
            return False
        finally:
            connection.close()
    def admin_unlock(user_id: int) -> bool:
        """Clear a locked account and reset failed login attempts."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                affected = cursor.execute(
                    "UPDATE users SET failed_login_attempts = 0, locked_until = NULL WHERE id = %s",
                    (user_id,),
                )
            connection.commit()
            return affected > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def admin_delete(user_id: int) -> tuple[bool, str]:
        """Delete a regular user account that has no emergency reports."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id, role FROM users WHERE id = %s LIMIT 1", (user_id,)
                )
                user = cursor.fetchone()
                if not user:
                    return False, "User account not found."
                if user.get("role") == "admin":
                    return False, "The administrator account cannot be deleted."

                cursor.execute(
                    "SELECT COUNT(*) AS total FROM emergency_reports WHERE user_id = %s",
                    (user_id,),
                )
                report_count = int((cursor.fetchone() or {}).get("total") or 0)
                if report_count > 0:
                    return (
                        False,
                        f"This user has {report_count} emergency report(s). Delete those reports first.",
                    )

                cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            connection.commit()
            return True, "User account deleted."
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


