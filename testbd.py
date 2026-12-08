from app.models.database import Database

db = Database()
print(db.fetch_one("SELECT 1 AS ok"))
print(db.fetch_one("SELECT %s AS name", ("Yusna",)))

try:
    print(db.__connection)
except AttributeError:
    print("Connection is private")

db.close()
