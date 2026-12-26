import math

import pymysql

from app.models.base_model import BaseModel
from app.utils.db import get_db_connection

DEFAULT_SHELTERS = (
    ("Kathmandu Relief Camp", "Kathmandu", 300, 27.7172, 85.3240),
    ("Lalitpur Relief Camp", "Lalitpur", 200, 27.6678, 85.3192),
    ("Bhaktapur Relief Camp", "Bhaktapur", 150, 27.6722, 85.4281),
)


class ShelterModel(BaseModel):

    @property
    def table(self):
        return "relief_camps"

    @staticmethod
    def ensure_schema():
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS relief_camps (
                        id INT NOT NULL AUTO_INCREMENT,
                        camp_name VARCHAR(120) NOT NULL,
                        location VARCHAR(255) NULL,
                        capacity INT NULL,
                        is_active TINYINT(1) NOT NULL DEFAULT 1,
                        latitude DECIMAL(10, 7) NULL,
                        longitude DECIMAL(10, 7) NULL,
                        manager_user_id INT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        UNIQUE KEY uq_relief_camps_name (camp_name),
                        UNIQUE KEY uq_relief_camps_manager (manager_user_id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    COLLATE=utf8mb4_unicode_ci
                    """
                )

                cursor.execute("SHOW COLUMNS FROM relief_camps")
                columns = {row["Field"] for row in cursor.fetchall()}
                if "latitude" not in columns:
                    cursor.execute(
                        "ALTER TABLE relief_camps "
                        "ADD COLUMN latitude DECIMAL(10, 7) NULL"
                    )
                if "longitude" not in columns:
                    cursor.execute(
                        "ALTER TABLE relief_camps "
                        "ADD COLUMN longitude DECIMAL(10, 7) NULL"
                    )
                if "manager_user_id" not in columns:
                    cursor.execute(
                        "ALTER TABLE relief_camps "
                        "ADD COLUMN manager_user_id INT NULL"
                    )

                cursor.execute(
                    "SHOW INDEX FROM relief_camps "
                    "WHERE Key_name = 'uq_relief_camps_manager'"
                )
                if not cursor.fetchone():
                    cursor.execute(
                        "ALTER TABLE relief_camps "
                        "ADD UNIQUE KEY uq_relief_camps_manager (manager_user_id)"
                    )

                cursor.execute(
                    """
                    SELECT 1
                    FROM information_schema.TABLE_CONSTRAINTS
                    WHERE CONSTRAINT_SCHEMA = DATABASE()
                      AND TABLE_NAME = 'relief_camps'
                      AND CONSTRAINT_NAME = 'fk_relief_camps_manager'
                      AND CONSTRAINT_TYPE = 'FOREIGN KEY'
                    """
                )
                if not cursor.fetchone():
                    cursor.execute(
                        """
                        ALTER TABLE relief_camps
                        ADD CONSTRAINT fk_relief_camps_manager
                            FOREIGN KEY (manager_user_id) REFERENCES users (id)
                            ON DELETE SET NULL ON UPDATE CASCADE
                        """
                    )

                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS shelter_occupants (
                        id INT NOT NULL AUTO_INCREMENT,
                        shelter_id INT NOT NULL,
                        full_name VARCHAR(120) NOT NULL,
                        phone VARCHAR(20) NULL,
                        people_count INT NOT NULL DEFAULT 1,
                        status VARCHAR(12) NOT NULL DEFAULT 'inside',
                        registered_by INT NULL,
                        registered_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        left_at DATETIME NULL,
                        PRIMARY KEY (id),
                        KEY idx_shelter_occupants_shelter_status
                            (shelter_id, status),
                        KEY idx_shelter_occupants_registered_by (registered_by),
                        CONSTRAINT fk_shelter_occupants_shelter
                            FOREIGN KEY (shelter_id) REFERENCES relief_camps (id)
                            ON DELETE CASCADE ON UPDATE CASCADE,
                        CONSTRAINT fk_shelter_occupants_user
                            FOREIGN KEY (registered_by) REFERENCES users (id)
                            ON DELETE SET NULL ON UPDATE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    COLLATE=utf8mb4_unicode_ci
                    """
                )

                for name, location, capacity, latitude, longitude in DEFAULT_SHELTERS:
                    cursor.execute(
                        "SELECT id FROM relief_camps WHERE camp_name = %s",
                        (name,),
                    )
                    existing = cursor.fetchone()
                    if existing:
                        cursor.execute(
                            """
                            UPDATE relief_camps
                            SET latitude = COALESCE(latitude, %s),
                                longitude = COALESCE(longitude, %s),
                                capacity = COALESCE(capacity, %s)
                            WHERE id = %s
                            """,
                            (latitude, longitude, capacity, existing["id"]),
                        )
                    else:
                        cursor.execute(
                            """
                            INSERT INTO relief_camps
                                (camp_name, location, capacity, is_active,
                                 latitude, longitude)
                            VALUES (%s, %s, %s, 1, %s, %s)
                            """,
                            (name, location, capacity, latitude, longitude),
                        )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _base_select():
        return """
            SELECT c.id, c.camp_name, c.location, c.capacity, c.is_active,
                   c.latitude, c.longitude, c.manager_user_id,
                   c.created_at, c.updated_at,
                   u.full_name AS manager_name, u.email AS manager_email,
                   COALESCE((
                       SELECT SUM(o.people_count)
                       FROM shelter_occupants o
                       WHERE o.shelter_id = c.id AND o.status = 'inside'
                   ), 0) AS occupancy
            FROM relief_camps c
            LEFT JOIN users u ON u.id = c.manager_user_id
        """

    @staticmethod
    def _format_shelter(row):
        capacity = int(row.get("capacity") or 0)
        occupancy = int(row.get("occupancy") or 0)
        available = max(capacity - occupancy, 0)
        if capacity > 0:
            percent = min(round((occupancy * 100.0) / capacity), 100)
        else:
            percent = 100
        return {
            "id": row["id"],
            "camp_name": row["camp_name"],
            "name": row["camp_name"],
            "location": row["location"] or "",
            "address": row["location"] or "",
            "capacity": capacity,
            "occupancy": occupancy,
            "available_beds": available,
            "occupancy_percent": percent,
            "status": "full" if available <= 0 else "available",
            "latitude": (
                float(row["latitude"]) if row.get("latitude") is not None else None
            ),
            "longitude": (
                float(row["longitude"]) if row.get("longitude") is not None else None
            ),
            "is_active": bool(row.get("is_active")),
            "manager_user_id": row.get("manager_user_id"),
            "manager_name": row.get("manager_name") or "",
            "manager_email": row.get("manager_email") or "",
        }

    @staticmethod
    def _fetch_shelters(where_clause="", params=()):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    ShelterModel._base_select() + where_clause,
                    params,
                )
                rows = cursor.fetchall()
            return [ShelterModel._format_shelter(row) for row in rows]
        finally:
            connection.close()

    @staticmethod
    def _distance_km(lat1, lng1, lat2, lng2):
        earth_radius_km = 6371.0
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        d_phi = math.radians(lat2 - lat1)
        d_lambda = math.radians(lng2 - lng1)
        value = (
            math.sin(d_phi / 2) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
        )
        return earth_radius_km * 2 * math.atan2(
            math.sqrt(value), math.sqrt(1 - value)
        )

    @staticmethod
    def _alternatives(full_shelter, shelters, limit=3):
        alternatives = []
        for other in shelters:
            if other["id"] == full_shelter["id"]:
                continue
            if other["available_beds"] <= 0:
                continue
            distance = None
            if (
                full_shelter["latitude"] is not None
                and full_shelter["longitude"] is not None
                and other["latitude"] is not None
                and other["longitude"] is not None
            ):
                distance = round(
                    ShelterModel._distance_km(
                        full_shelter["latitude"],
                        full_shelter["longitude"],
                        other["latitude"],
                        other["longitude"],
                    ),
                    1,
                )
            alternatives.append(
                {
                    "id": other["id"],
                    "name": other["camp_name"],
                    "address": other["location"],
                    "available_beds": other["available_beds"],
                    "distance_km": distance,
                }
            )
        alternatives.sort(
            key=lambda item: (
                item["distance_km"] is None,
                item["distance_km"] or 0,
                item["name"],
            )
        )
        return alternatives[:limit]

    @staticmethod
    def list_public():
        shelters = ShelterModel._fetch_shelters(
            " WHERE c.is_active = 1 ORDER BY c.camp_name"
        )
        for shelter in shelters:
            if shelter["status"] == "full":
                shelter["alternatives"] = ShelterModel._alternatives(
                    shelter, shelters
                )
            else:
                shelter["alternatives"] = []
        return shelters

    @staticmethod
    def list_all():
        return ShelterModel._fetch_shelters(
            " ORDER BY c.is_active DESC, c.camp_name"
        )

    @staticmethod
    def get_by_id(shelter_id):
        shelters = ShelterModel._fetch_shelters(
            " WHERE c.id = %s LIMIT 1",
            (shelter_id,),
        )
        return shelters[0] if shelters else None

    @staticmethod
    def find_by_manager(user_id):
        if not user_id:
            return None
        shelters = ShelterModel._fetch_shelters(
            " WHERE c.manager_user_id = %s LIMIT 1",
            (user_id,),
        )
        return shelters[0] if shelters else None

    @staticmethod
    def summarize(shelters):
        return {
            "shelter_count": len(shelters),
            "total_capacity": sum(item["capacity"] for item in shelters),
            "total_occupancy": sum(item["occupancy"] for item in shelters),
            "available_beds": sum(item["available_beds"] for item in shelters),
            "full_shelters": sum(
                1 for item in shelters if item["status"] == "full"
            ),
        }

    @staticmethod
    def list_occupants(shelter_id):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, full_name, phone, people_count, registered_at
                    FROM shelter_occupants
                    WHERE shelter_id = %s AND status = 'inside'
                    ORDER BY registered_at DESC, id DESC
                    """,
                    (shelter_id,),
                )
                rows = cursor.fetchall()
            occupants = []
            for row in rows:
                item = dict(row)
                item["people_count"] = int(item.get("people_count") or 0)
                occupants.append(item)
            return occupants
        finally:
            connection.close()

    @staticmethod
    def register_occupant(
        shelter_id,
        full_name,
        phone,
        people_count,
        registered_by,
    ):
        clean_name = (full_name or "").strip()
        if not clean_name:
            return False, "Enter the occupant's full name."
        if len(clean_name) > 120:
            return False, "Full name must be 120 characters or fewer."

        clean_phone = (phone or "").strip()
        if len(clean_phone) > 20:
            return False, "Phone number must be 20 characters or fewer."

        try:
            count = int(str(people_count).strip())
        except (TypeError, ValueError):
            return False, "Number of people must be a whole number."
        if count < 1:
            return False, "Number of people must be at least 1."
        if count > 100:
            return False, "Number of people must be 100 or fewer."

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, capacity
                    FROM relief_camps
                    WHERE id = %s AND is_active = 1
                    FOR UPDATE
                    """,
                    (shelter_id,),
                )
                shelter = cursor.fetchone()
                if not shelter:
                    connection.rollback()
                    return False, "Shelter not found or inactive."

                cursor.execute(
                    """
                    SELECT COALESCE(SUM(people_count), 0) AS occupancy
                    FROM shelter_occupants
                    WHERE shelter_id = %s AND status = 'inside'
                    """,
                    (shelter_id,),
                )
                occupancy_row = cursor.fetchone()
                occupancy = int((occupancy_row or {}).get("occupancy") or 0)
                capacity = int(shelter.get("capacity") or 0)
                if occupancy + count > capacity:
                    connection.rollback()
                    return False, "Not enough beds available at this shelter."

                cursor.execute(
                    """
                    INSERT INTO shelter_occupants
                        (shelter_id, full_name, phone, people_count,
                         status, registered_by)
                    VALUES (%s, %s, %s, %s, 'inside', %s)
                    """,
                    (
                        shelter_id,
                        clean_name,
                        clean_phone or None,
                        count,
                        registered_by,
                    ),
                )
            connection.commit()
            label = "person" if count == 1 else "people"
            return True, f"Registered {clean_name} ({count} {label})."
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def remove_occupant(shelter_id, occupant_id):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                affected = cursor.execute(
                    """
                    UPDATE shelter_occupants
                    SET status = 'left', left_at = NOW()
                    WHERE id = %s AND shelter_id = %s AND status = 'inside'
                    """,
                    (occupant_id, shelter_id),
                )
            connection.commit()
            return affected > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def update_capacity(shelter_id, capacity):
        try:
            clean_capacity = int(str(capacity).strip())
        except (TypeError, ValueError):
            return False, "Capacity must be a whole number."
        if clean_capacity < 1 or clean_capacity > 100000:
            return False, "Capacity must be between 1 and 100000."

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM relief_camps WHERE id = %s FOR UPDATE",
                    (shelter_id,),
                )
                if not cursor.fetchone():
                    connection.rollback()
                    return False, "Shelter not found."
                cursor.execute(
                    """
                    SELECT COALESCE(SUM(people_count), 0) AS occupancy
                    FROM shelter_occupants
                    WHERE shelter_id = %s AND status = 'inside'
                    """,
                    (shelter_id,),
                )
                occupancy_row = cursor.fetchone()
                occupancy = int((occupancy_row or {}).get("occupancy") or 0)
                if clean_capacity < occupancy:
                    connection.rollback()
                    return (
                        False,
                        "Capacity cannot be lower than current occupancy "
                        f"({occupancy}).",
                    )
                cursor.execute(
                    "UPDATE relief_camps SET capacity = %s WHERE id = %s",
                    (clean_capacity, shelter_id),
                )
            connection.commit()
            return True, "Shelter capacity updated."
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def assign_manager(shelter_id, user_id):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM relief_camps WHERE id = %s",
                    (shelter_id,),
                )
                if not cursor.fetchone():
                    connection.rollback()
                    return False, "Shelter not found."

                if user_id is None:
                    cursor.execute(
                        """
                        UPDATE relief_camps
                        SET manager_user_id = NULL
                        WHERE id = %s
                        """,
                        (shelter_id,),
                    )
                    connection.commit()
                    return True, "Manager removed from this shelter."

                cursor.execute(
                    "SELECT id, role, is_verified FROM users WHERE id = %s",
                    (user_id,),
                )
                user = cursor.fetchone()
                if not user or user.get("role") != "user":
                    connection.rollback()
                    return False, "Choose a regular user account."
                if not user.get("is_verified"):
                    connection.rollback()
                    return False, "That user account is not verified yet."

                cursor.execute(
                    """
                    SELECT id, camp_name
                    FROM relief_camps
                    WHERE manager_user_id = %s AND id <> %s
                    LIMIT 1
                    """,
                    (user_id, shelter_id),
                )
                other = cursor.fetchone()
                if other:
                    connection.rollback()
                    return (
                        False,
                        f"That user already manages {other['camp_name']}.",
                    )

                cursor.execute(
                    """
                    UPDATE relief_camps
                    SET manager_user_id = %s
                    WHERE id = %s
                    """,
                    (user_id, shelter_id),
                )
            connection.commit()
            return True, "Shelter manager assigned."
        except pymysql.err.IntegrityError:
            connection.rollback()
            return False, "That user already manages another shelter."
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
