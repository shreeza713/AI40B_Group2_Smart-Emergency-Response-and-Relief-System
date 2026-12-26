"""Community hazard reports with moderator verification and user confirmations."""

from app.utils.db import get_db_connection

HAZARD_CATEGORIES = (
    "Blocked road",
    "Fire",
    "Structural damage",
    "Flood",
    "Landslide",
    "Other",
)

HAZARD_STATUSES = ("pending", "verified", "rejected")


class CommunityHazardModel:
    """Store hazards reported by the community and who confirmed them."""

    @staticmethod
    def ensure_schema():
        """Create the hazard and confirmation tables when they are missing."""
        statements = (
            """
            CREATE TABLE IF NOT EXISTS community_hazard_reports (
                id INT NOT NULL AUTO_INCREMENT,
                user_id INT NOT NULL,
                category VARCHAR(40) NOT NULL,
                description VARCHAR(500) NOT NULL,
                location VARCHAR(255) NOT NULL,
                latitude DECIMAL(10, 7) NULL,
                longitude DECIMAL(10, 7) NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'pending',
                moderator_id INT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                verified_at TIMESTAMP NULL,
                PRIMARY KEY (id),
                KEY ix_community_hazards_status (status, created_at),
                CONSTRAINT fk_community_hazards_user
                    FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS community_hazard_confirmations (
                id INT NOT NULL AUTO_INCREMENT,
                hazard_id INT NOT NULL,
                user_id INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (id),
                UNIQUE KEY uq_hazard_confirmation (hazard_id, user_id),
                CONSTRAINT fk_hazard_confirmations_hazard
                    FOREIGN KEY (hazard_id) REFERENCES community_hazard_reports(id)
                    ON DELETE CASCADE,
                CONSTRAINT fk_hazard_confirmations_user
                    FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
        )
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                for statement in statements:
                    cursor.execute(statement)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def create(user_id, category, description, location, latitude=None, longitude=None):
        """Save a new hazard report as pending and return its id."""
        clean_category = (category or "").strip()
        clean_description = (description or "").strip()
        clean_location = (location or "").strip()

        if clean_category not in HAZARD_CATEGORIES:
            raise ValueError("Choose a valid hazard category.")
        if not clean_description:
            raise ValueError("Describe the hazard.")
        if len(clean_description) > 500:
            raise ValueError("Description must be 500 characters or fewer.")
        if not clean_location:
            raise ValueError("Enter the hazard location.")
        if len(clean_location) > 255:
            raise ValueError("Location must be 255 characters or fewer.")

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO community_hazard_reports (
                        user_id, category, description, location,
                        latitude, longitude
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        user_id,
                        clean_category,
                        clean_description,
                        clean_location,
                        latitude,
                        longitude,
                    ),
                )
                hazard_id = cursor.lastrowid
            connection.commit()
            return hazard_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _select(status):
        clauses = ""
        params = ()
        if status:
            clauses = "WHERE h.status = %s"
            params = (status,)
        return (
            f"""
            SELECT h.id, h.user_id, h.category, h.description, h.location,
                   h.latitude, h.longitude, h.status, h.created_at,
                   h.verified_at, COUNT(c.id) AS confirm_count
            FROM community_hazard_reports h
            LEFT JOIN community_hazard_confirmations c ON c.hazard_id = h.id
            {clauses}
            GROUP BY h.id
            ORDER BY h.created_at DESC, h.id DESC
            """,
            params,
        )

    @staticmethod
    def list_by_status(status=None, limit=50):
        """Return hazards with their confirmation count, newest first."""
        query, params = CommunityHazardModel._select(status)
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(query + " LIMIT %s", params + (int(limit),))
                return list(cursor.fetchall())
        finally:
            connection.close()

    @staticmethod
    def list_confirmed_by(user_id, limit=50):
        """Return the ids of hazards this user already confirmed."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT hazard_id
                    FROM community_hazard_confirmations
                    WHERE user_id = %s
                    ORDER BY id DESC
                    LIMIT %s
                    """,
                    (user_id, int(limit)),
                )
                return {row["hazard_id"] for row in cursor.fetchall()}
        finally:
            connection.close()

    @staticmethod
    def confirm(hazard_id, user_id):
        """Add one confirmation; a second click from the same user does nothing."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT IGNORE INTO community_hazard_confirmations
                        (hazard_id, user_id)
                    VALUES (%s, %s)
                    """,
                    (hazard_id, user_id),
                )
                added = cursor.rowcount > 0
            connection.commit()
            return added
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def set_status(hazard_id, status, moderator_id):
        """Verify or reject a hazard report."""
        if status not in ("verified", "rejected"):
            raise ValueError("Choose a valid moderation action.")

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE community_hazard_reports
                    SET status = %s,
                        moderator_id = %s,
                        verified_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    (status, moderator_id, hazard_id),
                )
                changed = cursor.rowcount > 0
            connection.commit()
            return changed
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def counts_by_status():
        """Return how many hazards are pending, verified and rejected."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT status, COUNT(*) AS total
                    FROM community_hazard_reports
                    GROUP BY status
                    """
                )
                rows = cursor.fetchall()
        finally:
            connection.close()

        totals = {status: 0 for status in HAZARD_STATUSES}
        for row in rows:
            totals[row["status"]] = row["total"]
        return totals
