"""User model built on raw SQL queries (no ORM)."""

from app.utils.db import Database


class UserModel:
    """User entity stored in the `users` table."""

    TABLE = "users"

    def __init__(
        self,
        id=None,
        full_name="",
        email="",
        phone="",
        password_hash="",
        role="operator",
        is_admin=False,
        department="",
        theme_preference="dark",
        email_alerts=True,
    ):
        self.id = id
        self.full_name = full_name
        self.email = email
        self.phone = phone
        self.password_hash = password_hash
        self.role = role
        self.is_admin = bool(is_admin)
        self.department = department or ""
        self.theme_preference = theme_preference or "dark"
        self.email_alerts = bool(email_alerts)

    @property
    def initials(self) -> str:
        """Return up to two uppercase initials for the user's avatar."""
        parts = [p[0].upper() for p in (self.full_name or "").strip().split() if p]
        return "".join(parts[:2]) or "U"

    @classmethod
    def from_row(cls, row) -> "UserModel | None":
        """Build a UserModel from a database row."""
        if row is None:
            return None
        return cls(
            id=row.get("id"),
            full_name=row.get("full_name", ""),
            email=row.get("email", ""),
            phone=row.get("phone", ""),
            password_hash=row.get("password_hash", ""),
            role=row.get("role", "operator"),
            is_admin=row.get("is_admin", False),
            department=row.get("department", ""),
            theme_preference=row.get("theme_preference", "dark"),
            email_alerts=row.get("email_alerts", True),
        )

    @classmethod
    def create(
        cls,
        full_name: str,
        email: str,
        phone: str,
        password_hash: str,
        role: str = "operator",
        is_admin: bool = False,
    ) -> int:
        """Insert a user with a raw SQL statement and return its id."""
        sql = (
            f"INSERT INTO {cls.TABLE} "
            "(full_name, email, phone, password_hash, role, is_admin) "
            "VALUES (%s, %s, %s, %s, %s, %s)"
        )
        return Database.insert(
            sql, (full_name, email, phone, password_hash, role, bool(is_admin))
        )

    @classmethod
    def find_by_id(cls, user_id):
        """Return one user by primary key."""
        sql = f"SELECT * FROM {cls.TABLE} WHERE id = %s"
        return cls.from_row(Database.fetch_one(sql, (user_id,)))

    @classmethod
    def find_by_identity(cls, identity: str):
        """Return one user matching an email address or phone number."""
        sql = f"SELECT * FROM {cls.TABLE} WHERE email = %s OR phone = %s"
        return cls.from_row(Database.fetch_one(sql, (identity, identity)))

    @classmethod
    def update_profile(cls, user_id: int, full_name: str, phone: str, department: str):
        """Update profile details for a user."""
        sql = (
            f"UPDATE {cls.TABLE} "
            "SET full_name = %s, phone = %s, department = %s "
            "WHERE id = %s"
        )
        return Database.execute(sql, (full_name, phone, department, user_id))

    @classmethod
    def update_settings(
        cls,
        user_id: int,
        theme_preference: str,
        email_alerts: bool,
        sms_alerts: bool = False,
        font_scale: str = "normal",
        reduce_motion: bool = False,
    ):
        """Update account preferences for a user."""
        sql = (
            f"UPDATE {cls.TABLE} "
            "SET theme_preference = %s, email_alerts = %s, sms_alerts = %s, "
            "font_scale = %s, reduce_motion = %s "
            "WHERE id = %s"
        )
        return Database.execute(
            sql,
            (
                theme_preference,
                bool(email_alerts),
                bool(sms_alerts),
                font_scale,
                bool(reduce_motion),
                user_id,
            ),
        )

    @classmethod
    def all(cls) -> list:
        """Return every user row."""
        sql = f"SELECT * FROM {cls.TABLE} ORDER BY id"
        return [cls.from_row(row) for row in Database.fetch_all(sql)]
