SECRET_KEY = "change-this-to-a-random-secret-key"

MYSQL_HOST = "localhost"
MYSQL_USER = "root"
try:
    from config_local import MYSQL_PASSWORD
except ImportError:
    MYSQL_PASSWORD = "your_mysql_password"
MYSQL_DATABASE = "student40b"
