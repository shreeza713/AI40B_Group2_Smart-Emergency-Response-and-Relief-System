from app.models.base_model import BaseModel
from app.utils.db import Database, get_db_connection


class ReportFlag(BaseModel):
    @property
    def table(self):
        return "report_flags"

    # Flags are stored one row per reason so the admin page can show why a report was held.
    @classmethod
    def for_report(cls, report_id):
        return Database.fetch_all(
            "SELECT id, report_id, flag_type, reason, created_at "
            "FROM report_flags WHERE report_id = %s ORDER BY id",
            (report_id,),
        )

    # Delete old flags first because an edit can remove a previous reason.
    @classmethod
    def replace_for_report(cls, report_id, flags, connection=None):
        owns_connection = connection is None
        if owns_connection:
            connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM report_flags WHERE report_id = %s",
                    (report_id,),
                )
                for flag in flags:
                    cursor.execute(
                        "INSERT INTO report_flags (report_id, flag_type, reason) "
                        "VALUES (%s, %s, %s)",
                        (
                            report_id,
                            flag["flag_type"],
                            flag["reason"][:255],
                        ),
                    )
            if owns_connection:
                connection.commit()
        except Exception:
            if owns_connection:
                connection.rollback()
            raise
        finally:
            if owns_connection:
                connection.close()
