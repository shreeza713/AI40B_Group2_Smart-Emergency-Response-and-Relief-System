"""User model built on raw SQL queries (no ORM)."""

from app.models.database import Database


class UserModel:
    """User entity stored in the `users` table."""

    TABLE = "users"

    def __init__(self, id=None, full_name="", email="", phone="", password_hash=""):
        self.id = id
        self.full_name = full_name
        self.email = email
        self.phone = phone
        self.password_hash = password_hash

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
        )

    @classmethod
    def create(cls, full_name: str, email: str, phone: str, password_hash: str) -> int:
        """Insert a user with a raw SQL statement and return its id."""
        sql = (
            f"INSERT INTO {cls.TABLE} (full_name, email, phone, password_hash) "
            "VALUES (%s, %s, %s, %s)"
        )
        return Database.insert(sql, (full_name, email, phone, password_hash))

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
    def all(cls) -> list:
        """Return every user row."""
        sql = f"SELECT * FROM {cls.TABLE} ORDER BY id"
        return [cls.from_row(row) for row in Database.fetch_all(sql)]
