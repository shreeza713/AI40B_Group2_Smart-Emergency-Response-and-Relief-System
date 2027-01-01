"""Responder assignment tracking with MySQL persistence."""

import logging
from datetime import datetime

from app.utils.db import get_db_connection

logger = logging.getLogger(__name__)


class AssignmentModel:
    """Store responder assignments in memory and mirror them to MySQL."""

    assignments = []

    @classmethod
    def ensure_schema(cls):
        """Create the assignment tracking table when it is missing."""
        try:
            connection = get_db_connection()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        CREATE TABLE IF NOT EXISTS responder_assignments (
                            id INT NOT NULL AUTO_INCREMENT,
                            incident_id INT NOT NULL,
                            incident_label VARCHAR(255) NULL,
                            responder_id INT NOT NULL,
                            responder_name VARCHAR(255) NOT NULL,
                            status VARCHAR(20) NOT NULL DEFAULT 'Pending',
                            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                            updated_at DATETIME NULL,
                            PRIMARY KEY (id),
                            KEY ix_responder_assignments_responder (responder_id),
                            KEY ix_responder_assignments_incident (incident_id),
                            KEY ix_responder_assignments_status (status)
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                        """
                    )
                connection.commit()
            finally:
                connection.close()
        except Exception:
            logger.debug("Could not create responder_assignments table")

    @classmethod
    def load_from_db(cls):
        """Load saved assignments so tracking survives server restarts."""
        try:
            connection = get_db_connection()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT id, incident_id, incident_label, responder_id,
                               responder_name, status, created_at
                        FROM responder_assignments
                        ORDER BY id
                        """
                    )
                    rows = list(cursor.fetchall() or [])
            finally:
                connection.close()
        except Exception:
            logger.debug("Could not load responder assignments")
            return

        loaded = []
        for row in rows:
            created = row.get("created_at")
            loaded.append(
                {
                    "id": row["id"],
                    "incident_id": row["incident_id"],
                    "incident_label": row.get("incident_label")
                    or f"#{row['incident_id']}",
                    "responder_id": row["responder_id"],
                    "responder_name": row["responder_name"],
                    "status": row["status"],
                    "created_at": (
                        created.strftime("%Y-%m-%d %H:%M")
                        if hasattr(created, "strftime")
                        else str(created or "")
                    ),
                }
            )
        cls.assignments = loaded

    @classmethod
    def get_all(cls):
        return cls.assignments

    @classmethod
    def create(cls, incident_id, responder, status="Pending", incident_label=None):
        local_id = max(
            (assignment.get("id") or 0 for assignment in cls.assignments),
            default=0,
        ) + 1
        assignment = {
            "id": local_id,
            "incident_id": incident_id,
            "incident_label": incident_label or f"#{incident_id}",
            "responder_id": responder["id"],
            "responder_name": responder["name"],
            "status": status,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

        cls.assignments.append(assignment)

        try:
            connection = get_db_connection()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO responder_assignments (
                            incident_id, incident_label, responder_id,
                            responder_name, status, created_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            incident_id,
                            assignment["incident_label"],
                            responder["id"],
                            responder["name"],
                            status,
                            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        ),
                    )
                    db_id = cursor.lastrowid
                connection.commit()
                if db_id:
                    assignment["id"] = db_id
            finally:
                connection.close()
        except Exception:
            logger.debug("Could not persist responder assignment")

        return assignment

    @classmethod
    def update(cls, assignment_id, status):
        for assignment in cls.assignments:
            if assignment["id"] == assignment_id:
                if assignment["status"] != "Pending":
                    return False
                if status not in ["Accepted", "Declined"]:
                    return False

                assignment["status"] = status
                try:
                    connection = get_db_connection()
                    try:
                        with connection.cursor() as cursor:
                            cursor.execute(
                                """
                                UPDATE responder_assignments
                                SET status = %s, updated_at = NOW()
                                WHERE id = %s AND status = 'Pending'
                                """,
                                (status, assignment_id),
                            )
                        connection.commit()
                    finally:
                        connection.close()
                except Exception:
                    logger.debug("Could not update responder assignment")
                return True

        return False

    @classmethod
    def get_active_workload(cls, responder_id):
        return sum(
            1
            for assignment in cls.assignments
            if assignment["responder_id"] == responder_id
            and assignment["status"]
            in ["Pending", "Accepted", "En Route"]
        )
