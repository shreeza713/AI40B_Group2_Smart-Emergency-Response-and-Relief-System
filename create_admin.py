
from getpass import getpass

from app import create_app
from app.models.user import User
from app.utils.db import get_db_connection


ADMIN_EMAIL = "adminresponza@gmail.com"
ADMIN_NAME = "RespONZa Administrator"


def create_admin():
    app = create_app()

    with app.app_context():

        password = getpass("Enter admin password: ")

        valid, message = User.validate_password(password)

        if not valid:
            print(message)
            return

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:

                cursor.execute(
                    "SELECT id FROM users WHERE email = %s",
                    (ADMIN_EMAIL,)
                )

                existing = cursor.fetchone()

                password_hash = User.hash_password(password)

                if existing:

                    confirm = input(
                        "Admin account exists. Update it? (y/N): "
                    )

                    if confirm.lower() != "y":
                        print("No changes made.")
                        return

                    cursor.execute(
                        """
                        UPDATE users
                        SET full_name = %s,
                            password_hash = %s,
                            role = 'admin',
                            is_verified = 1,
                            failed_login_attempts = 0,
                            locked_until = NULL,
                            otp_hash = NULL,
                            otp_purpose = NULL,
                            otp_expires_at = NULL,
                            otp_attempts = 0
                        WHERE id = %s
                        """,
                        (ADMIN_NAME, password_hash, existing["id"])
                    )

                else:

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
                        (ADMIN_NAME, ADMIN_EMAIL, password_hash)
                    )

            connection.commit()

            print("Admin account created/updated successfully!")

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()


if __name__ == "__main__":
    create_admin()
