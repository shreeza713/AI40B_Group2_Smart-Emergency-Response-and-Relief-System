"""Live victim locations (US 3.1)."""

from app.utils.db import Database


class VictimLocationModel:
    @staticmethod
    def save(report_id, latitude, longitude, accuracy_m=None):
        Database.execute(
            """
            INSERT INTO victim_locations
                (report_id, latitude, longitude, accuracy_m, updated_at)
            VALUES (%s, %s, %s, %s, NOW())
            ON DUPLICATE KEY UPDATE latitude = VALUES(latitude),
                longitude = VALUES(longitude),
                accuracy_m = VALUES(accuracy_m), updated_at = NOW()
            """,
            (report_id, latitude, longitude, accuracy_m),
        )

    @staticmethod
    def delete(report_id):
        Database.execute(
            "DELETE FROM victim_locations WHERE report_id = %s", (report_id,)
        )

    @staticmethod
    def list_active():
        rows = Database.fetch_all(
            """
            SELECT er.reference_id, er.emergency_type, er.severity, er.location,
                   v.latitude, v.longitude, v.accuracy_m,
                   TIMESTAMPDIFF(SECOND, v.updated_at, NOW()) AS age_seconds
            FROM victim_locations v
            JOIN emergency_reports er ON er.id = v.report_id
            WHERE er.status NOT IN ('Resolved', 'Closed')
            ORDER BY v.updated_at DESC
            """
        )
        for row in rows:
            row["latitude"] = float(row["latitude"])
            row["longitude"] = float(row["longitude"])
        return rows