"""Base model for RespONZa database models."""

from abc import ABC, abstractmethod

from app.utils.database import Database

class BaseModel(ABC):
    """Common database operations for all models."""

    @property
    @abstractmethod
    def table(self):
        """Every child model must define its database table."""
        pass

    def find_by_id(self, record_id):
        """Find a record using its ID."""
        connection = Database.connect()

        try:
            with connection.cursor() as cursor:
                query = f"SELECT * FROM `{self.table}` WHERE id = %s"
                cursor.execute(query, (record_id,))
                return cursor.fetchone()
        finally:
            connection.close()

    def find_all(self):
        """Retrieve all records from the table."""
        connection = Database.connect()

        try:
            with connection.cursor() as cursor:
                query = f"SELECT * FROM `{self.table}`"
                cursor.execute(query)
                return cursor.fetchall()
        finally:
            connection.close()

    def delete_by_id(self, record_id):
        """Delete a record using its ID."""
        connection = Database.connect()

        try:
            with connection.cursor() as cursor:
                query = f"DELETE FROM `{self.table}` WHERE id = %s"
                cursor.execute(query, (record_id,))
            connection.commit()
            return True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
            