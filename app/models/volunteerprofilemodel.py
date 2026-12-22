"""Persistence and validation for volunteer registration profiles."""

import math

from app.utils.db import get_db_connection


VOLUNTEER_SKILL_OPTIONS = (
    ("medical", "Medical care"),
    ("first_aid", "First aid"),
    ("search_rescue", "Search and rescue"),
    ("fire_safety", "Fire safety"),
    ("logistics", "Logistics"),
    ("transport", "Transportation"),
    ("communications", "Communications"),
    ("shelter_support", "Shelter support"),
)

_SKILL_LABELS = dict(VOLUNTEER_SKILL_OPTIONS)


class VolunteerProfileModel:
    """Store a volunteer's skills, availability, and location per user."""

    @staticmethod
    def ensure_schema():
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS volunteer_profiles (
                        user_id INT NOT NULL,
                        availability TINYINT(1) NOT NULL DEFAULT 0,
                        location VARCHAR(255) NOT NULL,
                        latitude DECIMAL(10, 7) NULL,
                        longitude DECIMAL(10, 7) NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id),
                        CONSTRAINT fk_volunteer_profile_user
                            FOREIGN KEY (user_id) REFERENCES users(id)
                            ON DELETE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS volunteer_profile_skills (
                        user_id INT NOT NULL,
                        skill VARCHAR(100) NOT NULL,
                        PRIMARY KEY (user_id, skill),
                        KEY ix_volunteer_profile_skills_skill (skill),
                        CONSTRAINT fk_volunteer_profile_skills_profile
                            FOREIGN KEY (user_id)
                            REFERENCES volunteer_profiles(user_id)
                            ON DELETE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    """
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _clean_profile(
        skills,
        other_skill,
        availability,
        location,
        latitude,
        longitude,
    ):
        if not isinstance(skills, (list, tuple)):
            raise ValueError("Choose at least one volunteer skill.")

        clean_skills = []
        for skill in skills:
            if not isinstance(skill, str) or skill not in _SKILL_LABELS:
                raise ValueError("Choose skills from the list.")
            if skill not in clean_skills:
                clean_skills.append(skill)

        if not isinstance(other_skill, str):
            raise ValueError("Additional skill must be text.")
        clean_other_skill = other_skill.strip()
        if len(clean_other_skill) > 80:
            raise ValueError("Additional skill must be 80 characters or fewer.")
        if clean_other_skill:
            clean_skills.append(f"other:{clean_other_skill}")
        if not clean_skills:
            raise ValueError("Choose at least one skill or enter an additional skill.")

        if availability not in ("0", "1", 0, 1, False, True):
            raise ValueError("Choose whether you are currently available.")
        clean_availability = availability in ("1", 1, True)

        if not isinstance(location, str):
            raise ValueError("Location must be text.")
        clean_location = location.strip()
        if not clean_location:
            raise ValueError("Enter your location or service area.")
        if len(clean_location) > 255:
            raise ValueError("Location must be 255 characters or fewer.")

        latitude_text = "" if latitude is None else str(latitude).strip()
        longitude_text = "" if longitude is None else str(longitude).strip()
        if bool(latitude_text) != bool(longitude_text):
            raise ValueError("Enter both coordinates or leave both blank.")

        clean_latitude = None
        clean_longitude = None
        if latitude_text:
            try:
                clean_latitude = float(latitude_text)
                clean_longitude = float(longitude_text)
            except ValueError as exc:
                raise ValueError("Coordinates must be valid numbers.") from exc
            if not math.isfinite(clean_latitude) or not -90 <= clean_latitude <= 90:
                raise ValueError("Latitude must be between -90 and 90 degrees.")
            if not math.isfinite(clean_longitude) or not -180 <= clean_longitude <= 180:
                raise ValueError("Longitude must be between -180 and 180 degrees.")

        return {
            "skills": clean_skills,
            "availability": clean_availability,
            "location": clean_location,
            "latitude": clean_latitude,
            "longitude": clean_longitude,
        }

    @staticmethod
    def get_for_user(user_id: int) -> dict:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT availability, location, latitude, longitude
                    FROM volunteer_profiles
                    WHERE user_id = %s
                    """,
                    (user_id,),
                )
                profile = cursor.fetchone()
                if profile is None:
                    return {
                        "registered": False,
                        "skills": [],
                        "other_skill": "",
                        "availability": False,
                        "location": "",
                        "latitude": None,
                        "longitude": None,
                    }

                cursor.execute(
                    """
                    SELECT skill
                    FROM volunteer_profile_skills
                    WHERE user_id = %s
                    ORDER BY skill
                    """,
                    (user_id,),
                )
                stored_skills = [row["skill"] for row in cursor.fetchall()]

            other_skills = [
                skill.removeprefix("other:")
                for skill in stored_skills
                if skill.startswith("other:")
            ]
            return {
                "registered": True,
                "skills": [skill for skill in stored_skills if skill in _SKILL_LABELS],
                "other_skill": ", ".join(other_skills),
                "availability": bool(profile["availability"]),
                "location": profile["location"],
                "latitude": (
                    float(profile["latitude"])
                    if profile["latitude"] is not None
                    else None
                ),
                "longitude": (
                    float(profile["longitude"])
                    if profile["longitude"] is not None
                    else None
                ),
            }
        finally:
            connection.close()

    @staticmethod
    def list_for_dispatch() -> list[dict]:
        """Return registered volunteer details for authorized dispatch matching."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT vp.user_id AS id, u.full_name AS name, vp.location,
                           vp.latitude AS lat, vp.longitude AS lon,
                           vp.availability AS available, vps.skill
                    FROM volunteer_profiles vp
                    JOIN users u ON u.id = vp.user_id
                    LEFT JOIN volunteer_profile_skills vps
                        ON vps.user_id = vp.user_id
                    WHERE u.role = 'user' AND u.is_verified = 1
                    ORDER BY u.full_name, vps.skill
                    """
                )
                rows = cursor.fetchall()

            volunteers = {}
            for row in rows:
                user_id = row["id"]
                volunteer = volunteers.setdefault(
                    user_id,
                    {
                        "id": user_id,
                        "name": row["name"],
                        "location": row["location"],
                        "lat": float(row["lat"]) if row["lat"] is not None else None,
                        "lon": float(row["lon"]) if row["lon"] is not None else None,
                        "available": bool(row["available"]),
                        "skills": [],
                        "skill_codes": [],
                        "equipment": [],
                    },
                )

                skill = row["skill"]
                if skill in _SKILL_LABELS:
                    volunteer["skill_codes"].append(skill)
                    volunteer["skills"].append(_SKILL_LABELS[skill])
                elif skill and skill.startswith("other:"):
                    volunteer["skills"].append(skill.split(":", 1)[1])

            return list(volunteers.values())
        finally:
            connection.close()

    @staticmethod
    def save_for_user(
        user_id: int,
        skills,
        other_skill,
        availability,
        location,
        latitude,
        longitude,
    ) -> None:
        profile = VolunteerProfileModel._clean_profile(
            skills,
            other_skill,
            availability,
            location,
            latitude,
            longitude,
        )
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO volunteer_profiles
                        (user_id, availability, location, latitude, longitude)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        availability = VALUES(availability),
                        location = VALUES(location),
                        latitude = VALUES(latitude),
                        longitude = VALUES(longitude)
                    """,
                    (
                        user_id,
                        profile["availability"],
                        profile["location"],
                        profile["latitude"],
                        profile["longitude"],
                    ),
                )
                cursor.execute(
                    "DELETE FROM volunteer_profile_skills WHERE user_id = %s",
                    (user_id,),
                )
                for skill in profile["skills"]:
                    cursor.execute(
                        """
                        INSERT INTO volunteer_profile_skills (user_id, skill)
                        VALUES (%s, %s)
                        """,
                        (user_id, skill),
                    )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
