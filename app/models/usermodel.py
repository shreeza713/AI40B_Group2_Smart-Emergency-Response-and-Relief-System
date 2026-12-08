from werkzeug.security import generate_password_hash, check_password_hash

from app.models.basemodel import BaseModel
from app.models.database import Database


class User(BaseModel):
    @property
    def table(self):
        return "users"

    def __init__(self, name=None, email=None, password=None, role="user"):
        self.id = None
        self.name = name
        self.email = email
        self.__password = None
        self.role = role
        self.created_at = None
        if password:
            self.set_password(password)

    @property
    def is_admin(self):
        return self.role == "admin"

    def set_password(self, plain_password):
        self.__password = generate_password_hash(plain_password)

    def check_password(self, plain_password):
        if self.__password is None:
            return False
        return check_password_hash(self.__password, plain_password)

    def save(self):
        db = Database()
        self.id = db.execute(
            "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
            (self.name, self.email, self.__password, self.role),
        )
        db.close()
        return self

    def update(self, user_id, update_password=False):
        db = Database()
        if update_password:
            db.execute(
                "UPDATE users SET name=%s, email=%s, password=%s, role=%s WHERE id=%s",
                (self.name, self.email, self.__password, self.role, user_id),
            )
        else:
            db.execute(
                "UPDATE users SET name=%s, email=%s, role=%s WHERE id=%s",
                (self.name, self.email, self.role, user_id),
            )
        db.close()

    def update_profile(self, user_id, update_password=False):
        db = Database()
        if update_password:
            db.execute(
                "UPDATE users SET name=%s, email=%s, password=%s WHERE id=%s",
                (self.name, self.email, self.__password, user_id),
            )
        else:
            db.execute(
                "UPDATE users SET name=%s, email=%s WHERE id=%s",
                (self.name, self.email, user_id),
            )
        db.close()

    @classmethod
    def from_row(cls, row):
        user = cls(row["name"], row["email"], None, row["role"])
        user.id = row["id"]
        user.created_at = row["created_at"]
        user.__password = row["password"]
        return user

    @classmethod
    def find_by_email(cls, email):
        row = cls().find_by("email", email)
        return cls.from_row(row) if row else None

    @classmethod
    def all(cls):
        rows = cls().find_all("created_at DESC")
        return [cls.from_row(row) for row in rows]

    @classmethod
    def authenticate(cls, email, password):
        user = cls.find_by_email(email)
        if user and user.check_password(password):
            return user
        return None
