
from app import create_app
from app.utils.database import Database

app = create_app()

try:
    with app.app_context():
        db = Database()

        with db.connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE() AS db_name")
            result = cursor.fetchone()

            print("Database connected successfully!")
            print("Connected database:", result["db_name"])

        db.close()

except Exception as error:
    print("Database connection failed!")
    print(error)
