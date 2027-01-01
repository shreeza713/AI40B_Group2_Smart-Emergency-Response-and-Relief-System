"""Structured emergency report model backed by MySQL (responza_db.emergency_reports)."""

from datetime import datetime, timedelta
from difflib import SequenceMatcher
import math
from pathlib import Path
import re
import secrets

import pymysql

from app.models.analysismodel import ReportAnalyzer
from app.models.base_model import BaseModel
from app.models.reportflag import ReportFlag
from app.utils.db import Database, get_db_connection

_REF_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_WORD_RE = re.compile(r"[a-z0-9]+")

_RELATED_TYPE_GROUPS = (
    {"Fire", "Building Collapse"},
    {"Flood", "Landslide", "Earthquake"},
    {"Medical Emergency", "Road Accident", "Rescue Required"},
)


def _tokenize(text: str) -> set[str]:
    return set(_WORD_RE.findall((text or "").lower()))


def _text_similarity(text_a: str, text_b: str) -> float:
    norm_a = " ".join(_WORD_RE.findall((text_a or "").lower()))
    norm_b = " ".join(_WORD_RE.findall((text_b or "").lower()))
    if not norm_a or not norm_b:
        return 0.0

    tokens_a = set(norm_a.split())
    tokens_b = set(norm_b.split())
    union = tokens_a | tokens_b
    jaccard = (len(tokens_a & tokens_b) / len(union)) if union else 0.0
    seq_ratio = SequenceMatcher(None, norm_a, norm_b).ratio()
    return max(jaccard, seq_ratio)


def _location_similarity(loc_a: str, loc_b: str) -> float:
    norm_a = " ".join(_WORD_RE.findall((loc_a or "").lower()))
    norm_b = " ".join(_WORD_RE.findall((loc_b or "").lower()))
    if not norm_a or not norm_b:
        return 0.0
    if norm_a == norm_b:
        return 1.0
    if len(norm_a) >= 5 and len(norm_b) >= 5 and (norm_a in norm_b or norm_b in norm_a):
        return 0.85
    return _text_similarity(norm_a, norm_b)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two GPS points."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius_km * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _are_related_types(type_a: str, type_b: str) -> bool:
    if type_a == type_b:
        return True
    return any(type_a in grp and type_b in grp for grp in _RELATED_TYPE_GROUPS)


class EmergencyReport(BaseModel):
    """Handles validation, duplicate detection, reference IDs, and MySQL persistence."""

    EMERGENCY_TYPES = (
        "Fire",
        "Medical Emergency",
        "Road Accident",
        "Flood",
        "Landslide",
        "Earthquake",
        "Building Collapse",
        "Rescue Required",
        "Other",
    )

    SEVERITY_LEVELS = ("Low", "Medium", "High", "Critical")

    STATUS_CHOICES = (
        "Submitted",
        "Pending",
        "Active",
        "In Progress",
        "Resolved",
        "Closed",
    )

    ACTIVE_STATUSES = ("Submitted", "Pending", "Active", "In Progress")

    MIN_DESCRIPTION_LENGTH = 15
    MAX_DESCRIPTION_LENGTH = 3000
    MAX_LOCATION_LENGTH = 255

    @property
    def table(self):
        return "emergency_reports"

    @classmethod
    def ensure_schema(cls):
        schema_path = (
            Path(__file__).resolve().parents[2]
            / "database"
            / "migrations"
            / "001_create_emergency_reports.sql"
        )
        schema = schema_path.read_text(encoding="utf-8")
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(schema)
                cursor.execute("SHOW COLUMNS FROM emergency_reports")
                columns = {list(row.values())[0] for row in cursor.fetchall()}
                # Add new columns on existing databases so old installs do not need a reset.
                additions = {
                    "assigned_resources": "VARCHAR(255) NULL",
                    "auto_severity": "ENUM('Low','Medium','High','Critical') NULL",
                    "confidence": "INT NOT NULL DEFAULT 0",
                    "urgency_score": "INT NOT NULL DEFAULT 0",
                    "urgency_label": "VARCHAR(12) NOT NULL DEFAULT 'Normal'",
                    "is_urgent": "TINYINT(1) NOT NULL DEFAULT 0",
                    "escalated": "TINYINT(1) NOT NULL DEFAULT 0",
                    "spam_score": "INT NOT NULL DEFAULT 0",
                    "is_spam": "TINYINT(1) NOT NULL DEFAULT 0",
                    "is_false": "TINYINT(1) NOT NULL DEFAULT 0",
                    "override_severity": "ENUM('Low','Medium','High','Critical') NULL",
                    "override_by": "VARCHAR(120) NULL",
                    "override_at": "DATETIME NULL",
                }
                for column, definition in additions.items():
                    if column not in columns:
                        cursor.execute(
                            f"ALTER TABLE emergency_reports ADD COLUMN {column} {definition}"
                        )
                # Old reports need an automatic value before effective severity is used.
                cursor.execute(
                    "UPDATE emergency_reports SET auto_severity = severity "
                    "WHERE auto_severity IS NULL"
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS report_flags (
                        id INT NOT NULL AUTO_INCREMENT,
                        report_id INT NOT NULL,
                        flag_type VARCHAR(16) NOT NULL,
                        reason VARCHAR(255) NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        KEY idx_report_flags_report_id (report_id),
                        CONSTRAINT fk_report_flags_report
                            FOREIGN KEY (report_id) REFERENCES emergency_reports (id)
                            ON DELETE CASCADE ON UPDATE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                    """
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @classmethod
    def _decorate_report(cls, row):
        if not row:
            return row
        flags = ReportFlag.for_report(row["id"])
        auto_severity = row.get("auto_severity") or row.get("severity")
        override_severity = row.get("override_severity")
        row["flags"] = flags
        row["flag_reasons"] = [flag["reason"] for flag in flags]
        row["auto_severity"] = auto_severity
        # Override comes first, then automatic, then the reporter's choice.
        row["effective_severity"] = (
            override_severity or auto_severity or row.get("severity")
        )
        row["is_overridden"] = bool(override_severity)
        row["is_urgent"] = bool(row.get("is_urgent"))
        row["escalated"] = bool(row.get("escalated"))
        row["is_spam"] = bool(row.get("is_spam"))
        row["is_false"] = bool(row.get("is_false"))
        row["is_flagged"] = row["is_spam"] or row["is_false"]
        row["confidence"] = int(row.get("confidence") or 0)
        row["urgency_score"] = int(row.get("urgency_score") or 0)
        row["urgency_label"] = row.get("urgency_label") or "Normal"
        row["spam_score"] = int(row.get("spam_score") or 0)
        return row

    @classmethod
    def validate_coordinates(cls, latitude_raw, longitude_raw):
        """Validate optional GPS latitude and longitude pair."""
        lat_str = "" if latitude_raw is None else str(latitude_raw).strip()
        lng_str = "" if longitude_raw is None else str(longitude_raw).strip()

        if not lat_str and not lng_str:
            return True, None, None, None

        if not lat_str or not lng_str:
            return (
                False,
                None,
                None,
                "Please provide both latitude and longitude, or leave both blank.",
            )

        try:
            lat = float(lat_str)
            lng = float(lng_str)
        except ValueError:
            return (
                False,
                None,
                None,
                "GPS coordinates must be valid decimal numbers.",
            )

        if not (math.isfinite(lat) and math.isfinite(lng)):
            return (
                False,
                None,
                None,
                "GPS coordinates must be finite numbers.",
            )

        if not (-90.0 <= lat <= 90.0):
            return (
                False,
                None,
                None,
                "Latitude must be between -90 and 90 degrees.",
            )

        if not (-180.0 <= lng <= 180.0):
            return (
                False,
                None,
                None,
                "Longitude must be between -180 and 180 degrees.",
            )

        return True, round(lat, 7), round(lng, 7), None

    @classmethod
    def validate_payload(
        cls,
        emergency_type: str,
        severity: str,
        description: str,
        location: str,
        latitude_raw=None,
        longitude_raw=None,
    ):
        """Validate all structured emergency report fields server-side."""
        clean_type = (emergency_type or "").strip()
        clean_severity = (severity or "").strip()
        clean_desc = (description or "").strip()
        clean_loc = (location or "").strip()

        if clean_type not in cls.EMERGENCY_TYPES:
            return False, None, "Please select a valid emergency type."

        if clean_severity not in cls.SEVERITY_LEVELS:
            return False, None, "Please select a valid severity level (Low, Medium, High, or Critical)."

        if not clean_desc:
            return False, None, "Please enter a description of the emergency."

        if len(clean_desc) < cls.MIN_DESCRIPTION_LENGTH:
            return (
                False,
                None,
                f"Description must be at least {cls.MIN_DESCRIPTION_LENGTH} characters long.",
            )

        if len(clean_desc) > cls.MAX_DESCRIPTION_LENGTH:
            return (
                False,
                None,
                f"Description cannot exceed {cls.MAX_DESCRIPTION_LENGTH} characters.",
            )

        if not clean_loc:
            return (
                False,
                None,
                "Please enter the emergency location or detect your GPS location.",
            )

        if len(clean_loc) > cls.MAX_LOCATION_LENGTH:
            return (
                False,
                None,
                f"Location cannot exceed {cls.MAX_LOCATION_LENGTH} characters.",
            )

        coords_ok, lat, lng, coord_err = cls.validate_coordinates(
            latitude_raw, longitude_raw
        )
        if not coords_ok:
            return False, None, coord_err

        return (
            True,
            {
                "emergency_type": clean_type,
                "severity": clean_severity,
                "description": clean_desc,
                "location": clean_loc,
                "latitude": lat,
                "longitude": lng,
            },
            None,
        )

    @classmethod
    def validate_analysis_payload(cls, emergency_type: str, description: str):
        clean_type = (emergency_type or "").strip()
        clean_desc = (description or "").strip()

        if clean_type not in cls.EMERGENCY_TYPES:
            return False, None, "Please select a valid emergency type."

        if not clean_desc:
            return False, None, "Please enter a description of the emergency."

        if len(clean_desc) < cls.MIN_DESCRIPTION_LENGTH:
            return (
                False,
                None,
                f"Description must be at least {cls.MIN_DESCRIPTION_LENGTH} characters long.",
            )

        if len(clean_desc) > cls.MAX_DESCRIPTION_LENGTH:
            return (
                False,
                None,
                f"Description cannot exceed {cls.MAX_DESCRIPTION_LENGTH} characters.",
            )

        return (
            True,
            {"emergency_type": clean_type, "description": clean_desc},
            None,
        )

    @staticmethod
    def generate_reference_id(submitted_at: datetime | None = None) -> str:
        """Generate a unique readable reference ID like RSP-2026-A7K9M2Q4."""
        ts = submitted_at or datetime.now()
        suffix = "".join(secrets.choice(_REF_ALPHABET) for _ in range(8))
        return f"RSP-{ts:%Y}-{suffix}"

    @classmethod
    def find_potential_duplicate(
        cls,
        emergency_type: str,
        description: str,
        location: str,
        latitude: float | None = None,
        longitude: float | None = None,
        window_minutes: int = 60,
        distance_km: float = 1.0,
        exclude_report_id: int | None = None,
    ):
        """Return the closest recent matching emergency report, or None."""
        cutoff = datetime.now() - timedelta(minutes=max(1, int(window_minutes)))
        # Ignore flagged reports in duplicate checks so spam cannot hide a genuine report.
        where_clauses = ["submitted_at >= %s", "is_spam = 0", "is_false = 0"]
        params = [cutoff]
        # An edited report should not match itself.
        if exclude_report_id is not None:
            where_clauses.append("id != %s")
            params.append(exclude_report_id)
        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT id, reference_id, emergency_type, severity,
                           description, location, latitude, longitude, submitted_at
                    FROM emergency_reports
                    WHERE {' AND '.join(where_clauses)}
                    ORDER BY submitted_at DESC
                    LIMIT 100
                    """,
                    tuple(params),
                )
                candidates = cursor.fetchall()
        finally:
            connection.close()

        best_match = None
        best_score = 0.0

        for row in candidates:
            row_type = row.get("emergency_type", "")
            same_type = row_type == emergency_type
            related_type = _are_related_types(row_type, emergency_type)

            if not related_type:
                continue

            desc_sim = _text_similarity(description, row.get("description", ""))
            loc_sim = _location_similarity(location, row.get("location", ""))

            row_lat = row.get("latitude")
            row_lng = row.get("longitude")
            dist_km = None
            if (
                latitude is not None
                and longitude is not None
                and row_lat is not None
                and row_lng is not None
            ):
                dist_km = _haversine_km(
                    float(latitude),
                    float(longitude),
                    float(row_lat),
                    float(row_lng),
                )

            gps_nearby = dist_km is not None and dist_km <= distance_km
            gps_very_close = dist_km is not None and dist_km <= min(0.35, distance_km)

            is_match = False
            reason = ""
            score = 0.0

            if same_type and gps_nearby and (desc_sim >= 0.25 or loc_sim >= 0.40 or gps_very_close):
                is_match = True
                reason = f"Same emergency type within {dist_km:.2f} km"
                score = 3.0 - min(dist_km, 2.0) + desc_sim
            elif same_type and desc_sim >= 0.55 and (loc_sim >= 0.45 or gps_nearby):
                is_match = True
                reason = "Same emergency type with similar description and location"
                score = 2.0 + desc_sim + loc_sim
            elif same_type and loc_sim >= 0.75:
                is_match = True
                reason = "Same emergency type reported at the same location"
                score = 1.8 + loc_sim
            elif related_type and gps_very_close and desc_sim >= 0.55:
                is_match = True
                reason = f"Similar incident reported within {dist_km:.2f} km"
                score = 1.5 + desc_sim

            if is_match and score > best_score:
                best_score = score
                best_match = {
                    "id": row["id"],
                    "reference_id": row["reference_id"],
                    "emergency_type": row["emergency_type"],
                    "severity": row["severity"],
                    "location": row["location"],
                    "submitted_at": row["submitted_at"],
                    "distance_km": round(dist_km, 2) if dist_km is not None else None,
                    "match_reason": reason,
                }

        return best_match

    @classmethod
    def create(
        cls,
        user_id: int,
        emergency_type: str,
        severity: str,
        description: str,
        location: str,
        latitude: float | None = None,
        longitude: float | None = None,
        duplicate_of: str | None = None,
    ) -> dict:
        """Insert a validated emergency report with a server-generated timestamp and unique reference ID."""
        submitted_at = datetime.now().replace(microsecond=0)
        # Keep the reporter severity and store the analyzer result in separate columns.
        analysis = ReportAnalyzer.analyze(emergency_type, description)
        resolved_dup_of = None
        is_duplicate = 0

        if duplicate_of:
            existing = cls.find_by_reference_id(duplicate_of)
            if existing:
                resolved_dup_of = existing["reference_id"]
                is_duplicate = 1

        connection = get_db_connection()
        try:
            for _ in range(5):
                reference_id = cls.generate_reference_id(submitted_at)
                try:
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            INSERT INTO emergency_reports (
                                reference_id,
                                user_id,
                                emergency_type,
                                severity,
                                description,
                                location,
                                latitude,
                                longitude,
                                submitted_at,
                                is_duplicate,
                                duplicate_of,
                                status,
                                auto_severity,
                                confidence,
                                urgency_score,
                                urgency_label,
                                is_urgent,
                                escalated,
                                spam_score,
                                is_spam,
                                is_false
                            )
                            VALUES (
                                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                                'Submitted', %s, %s, %s, %s, %s, %s, %s, %s, %s
                            )
                            """,
                            (
                                reference_id,
                                user_id,
                                emergency_type,
                                severity,
                                description,
                                location,
                                latitude,
                                longitude,
                                submitted_at,
                                is_duplicate,
                                resolved_dup_of,
                                analysis["auto_severity"],
                                analysis["confidence"],
                                analysis["urgency_score"],
                                analysis["urgency_label"],
                                1 if analysis["is_urgent"] else 0,
                                1 if analysis["escalated"] else 0,
                                analysis["spam_score"],
                                1 if analysis["is_spam"] else 0,
                                1 if analysis["is_false"] else 0,
                            ),
                        )
                        report_id = cursor.lastrowid
                    ReportFlag.replace_for_report(
                        report_id=report_id,
                        flags=analysis["flags"],
                        connection=connection,
                    )
                    connection.commit()
                    return cls.find_by_reference_id(reference_id)
                except pymysql.err.IntegrityError:
                    connection.rollback()
                    continue

            raise RuntimeError("Could not generate a unique reference ID.")
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @classmethod
    def find_by_reference_id(cls, reference_id: str):
        """Fetch a single emergency report by its unique reference ID."""
        cleaned = (reference_id or "").strip().upper()
        if not cleaned:
            return None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT er.*, u.full_name AS reporter_name
                    FROM emergency_reports er
                    LEFT JOIN users u ON u.id = er.user_id
                    WHERE er.reference_id = %s
                    LIMIT 1
                    """,
                    (cleaned,),
                )
                row = cursor.fetchone()
        finally:
            connection.close()
        return cls._decorate_report(row)

    @classmethod
    def recent_by_user(cls, user_id: int, limit: int = 10) -> list:
        """Fetch recent structured emergency reports submitted by one user."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, reference_id, emergency_type, severity, location,
                           latitude, longitude, submitted_at, is_duplicate,
                           duplicate_of, status, auto_severity, confidence,
                           urgency_score, urgency_label, is_urgent, escalated,
                           spam_score, is_spam, is_false, override_severity
                    FROM emergency_reports
                    WHERE user_id = %s
                    ORDER BY submitted_at DESC, id DESC
                    LIMIT %s
                    """,
                    (user_id, limit),
                )
                rows = list(cursor.fetchall())
        finally:
            connection.close()
        return [cls._decorate_report(row) for row in rows]

    @classmethod
    def list_for_live_map(
        cls,
        emergency_type: str = "all",
        status: str = "active",
        region: str = "",
    ) -> dict:
        """Query MySQL emergency_reports for the Admin Live Map with parameterized filters."""
        # Flagged reports stay off the live map until a dispatcher reviews them.
        where_clauses = ["er.is_spam = 0", "er.is_false = 0", "er.reference_id NOT LIKE %s"]
        params = ["RSP-2026-DEMO%"]

        clean_type = (emergency_type or "").strip()
        if clean_type and clean_type.lower() != "all":
            where_clauses.append("er.emergency_type = %s")
            params.append(clean_type)

        clean_status = (status or "active").strip()
        if clean_status.lower() == "active":
            where_clauses.append("er.status NOT IN ('Resolved', 'Closed')")
        elif clean_status.lower() != "all":
            where_clauses.append("LOWER(TRIM(er.status)) = LOWER(%s)")
            params.append(clean_status)

        clean_region = (region or "").strip()
        if clean_region and clean_region.lower() != "all":
            where_clauses.append("er.location LIKE %s")
            params.append(f"%{clean_region}%")

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        sql = f"""
            SELECT er.id, er.reference_id, er.emergency_type, er.severity,
                   er.description, er.location, er.latitude, er.longitude,
                   er.submitted_at, er.status, er.assigned_resources,
                   er.is_duplicate, er.duplicate_of,
                   u.full_name AS reporter_name
            FROM emergency_reports er
            LEFT JOIN users u ON u.id = er.user_id
            {where_sql}
            ORDER BY FIELD(
                         COALESCE(er.override_severity, er.auto_severity, er.severity),
                         'Critical', 'High', 'Medium', 'Low'
                     ),
                     er.submitted_at DESC, er.id DESC
            LIMIT 250
        """

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                rows = list(cursor.fetchall())
        finally:
            connection.close()

        mapped = []
        unmapped = []
        for row in rows:
            lat = row.get("latitude")
            lng = row.get("longitude")
            submitted = row.get("submitted_at")
            record = {
                "id": row["id"],
                "reference_id": row["reference_id"],
                "emergency_type": row["emergency_type"],
                "severity": row["severity"],
                "description": row["description"],
                "location": row["location"],
                "latitude": float(lat) if lat is not None else None,
                "longitude": float(lng) if lng is not None else None,
                "submitted_at": (
                    submitted.strftime("%Y-%m-%d %H:%M:%S")
                    if hasattr(submitted, "strftime")
                    else str(submitted)
                ),
                "status": row.get("status") or "Submitted",
                "assigned_resources": row.get("assigned_resources") or "",
                "reporter_name": row.get("reporter_name") or "",
                "is_duplicate": bool(row.get("is_duplicate")),
                "duplicate_of": row.get("duplicate_of") or "",
            }
            if record["latitude"] is not None and record["longitude"] is not None:
                mapped.append(record)
            else:
                unmapped.append(record)

        return {
            "incidents": mapped,
            "unmapped_incidents": unmapped,
            "mapped_count": len(mapped),
            "unmapped_count": len(unmapped),
            "total_matching": len(rows),
        }

    # ------------------------------------------------------------------
    # Admin report controls (used only by admin-only routes)
    # ------------------------------------------------------------------
    @classmethod
    def admin_list(
        cls,
        status: str = "all",
        emergency_type: str = "all",
        search: str = "",
    ) -> list:
        """List emergency reports for the Admin Report Control page."""
        where_clauses = []
        params = []

        clean_status = (status or "all").strip()
        if clean_status and clean_status.lower() != "all":
            where_clauses.append("er.status = %s")
            params.append(clean_status)

        clean_type = (emergency_type or "all").strip()
        if clean_type and clean_type.lower() != "all":
            where_clauses.append("er.emergency_type = %s")
            params.append(clean_type)

        clean_search = (search or "").strip()
        if clean_search:
            like = f"%{clean_search}%"
            where_clauses.append(
                "(er.reference_id LIKE %s OR er.location LIKE %s OR er.description LIKE %s OR COALESCE(u.full_name, '') LIKE %s)"
            )
            params.extend([like, like, like, like])

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        # Genuine reports come first, then by effective severity.
        sql = f"""
            SELECT er.id, er.reference_id, er.emergency_type, er.severity,
                   er.description, er.location, er.latitude, er.longitude,
                   er.submitted_at, er.status,
                   er.assigned_resources, er.user_id, er.is_duplicate,
                   er.duplicate_of, er.auto_severity,
                   er.confidence, er.urgency_score, er.urgency_label,
                   er.is_urgent, er.escalated, er.spam_score, er.is_spam,
                   er.is_false, er.override_severity, er.override_by,
                   er.override_at,
                   COALESCE(u.full_name, 'Unknown user') AS reporter_name,
                   u.email AS reporter_email
            FROM emergency_reports er
            LEFT JOIN users u ON u.id = er.user_id
            {where_sql}
            ORDER BY (er.is_spam = 1 OR er.is_false = 1),
                     FIELD(
                         COALESCE(er.override_severity, er.auto_severity, er.severity),
                         'Critical', 'High', 'Medium', 'Low'
                     ),
                     er.submitted_at DESC, er.id DESC
        """

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                rows = list(cursor.fetchall())
        finally:
            connection.close()
        return [cls._decorate_report(row) for row in rows]

    @classmethod
    def find_admin_by_id(cls, report_id: int):
        row = Database.fetch_one(
            """
            SELECT er.*, COALESCE(u.full_name, 'Unknown user') AS reporter_name,
                   u.email AS reporter_email
            FROM emergency_reports er
            LEFT JOIN users u ON u.id = er.user_id
            WHERE er.id = %s
            LIMIT 1
            """,
            (report_id,),
        )
        return cls._decorate_report(row)

    @classmethod
    def update_details(
        cls,
        report_id: int,
        emergency_type: str,
        description: str,
        window_minutes: int = 60,
        distance_km: float = 1.0,
    ):
        valid, cleaned, error = cls.validate_analysis_payload(
            emergency_type, description
        )
        if not valid:
            raise ValueError(error)

        existing = Database.fetch_one(
            "SELECT id, reference_id, emergency_type, description, location, "
            "latitude, longitude FROM emergency_reports WHERE id = %s LIMIT 1",
            (report_id,),
        )
        if not existing:
            return None

        # Editing a report can change severity, flags, and duplicate status.
        analysis = ReportAnalyzer.analyze(
            cleaned["emergency_type"], cleaned["description"]
        )
        duplicate = cls.find_potential_duplicate(
            emergency_type=cleaned["emergency_type"],
            description=cleaned["description"],
            location=existing["location"],
            latitude=existing["latitude"],
            longitude=existing["longitude"],
            window_minutes=window_minutes,
            distance_km=distance_km,
            exclude_report_id=report_id,
        )
        is_duplicate = 1 if duplicate else 0
        duplicate_of = duplicate["reference_id"] if duplicate else None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE emergency_reports
                    SET emergency_type = %s,
                        description = %s,
                        auto_severity = %s,
                        confidence = %s,
                        urgency_score = %s,
                        urgency_label = %s,
                        is_urgent = %s,
                        escalated = %s,
                        spam_score = %s,
                        is_spam = %s,
                        is_false = %s,
                        is_duplicate = %s,
                        duplicate_of = %s
                    WHERE id = %s
                    """,
                    (
                        cleaned["emergency_type"],
                        cleaned["description"],
                        analysis["auto_severity"],
                        analysis["confidence"],
                        analysis["urgency_score"],
                        analysis["urgency_label"],
                        1 if analysis["is_urgent"] else 0,
                        1 if analysis["escalated"] else 0,
                        analysis["spam_score"],
                        1 if analysis["is_spam"] else 0,
                        1 if analysis["is_false"] else 0,
                        is_duplicate,
                        duplicate_of,
                        report_id,
                    ),
                )
            ReportFlag.replace_for_report(
                report_id=report_id,
                flags=analysis["flags"],
                connection=connection,
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return cls.find_admin_by_id(report_id)

    @classmethod
    def set_severity_override(cls, report_id: int, severity: str, admin_name: str):
        existing = Database.fetch_one(
            "SELECT id FROM emergency_reports WHERE id = %s LIMIT 1",
            (report_id,),
        )
        if not existing:
            return False
        clean_severity = (severity or "").strip()
        # Empty or auto clears the override and falls back to the analyzer.
        if clean_severity.lower() in ("auto", "automatic", ""):
            Database.execute(
                "UPDATE emergency_reports SET override_severity = NULL, "
                "override_by = NULL, override_at = NULL WHERE id = %s",
                (report_id,),
            )
            return True
        if clean_severity not in cls.SEVERITY_LEVELS:
            raise ValueError("Please select a valid severity level.")
        Database.execute(
            "UPDATE emergency_reports SET override_severity = %s, "
            "override_by = %s, override_at = NOW() WHERE id = %s",
            (clean_severity, (admin_name or "Admin")[:120], report_id),
        )
        return True

    @classmethod
    def admin_counts(cls) -> dict:
        """Return report totals for the Admin Dashboard."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS total_reports,
                           COALESCE(SUM(status NOT IN ('Resolved', 'Closed')), 0) AS active_reports,
                           COALESCE(SUM(
                               COALESCE(override_severity, auto_severity, severity) = 'Critical'
                               AND status NOT IN ('Resolved', 'Closed')
                               AND is_spam = 0 AND is_false = 0
                           ), 0) AS critical_reports,
                           COALESCE(SUM(is_spam = 1 OR is_false = 1), 0) AS suspected_reports,
                           COALESCE(SUM(
                               is_urgent = 1 AND is_spam = 0 AND is_false = 0
                           ), 0) AS urgent_reports,
                           COALESCE(SUM(
                               escalated = 1 AND is_spam = 0 AND is_false = 0
                           ), 0) AS escalated_reports
                    FROM emergency_reports
                    """
                )
                row = cursor.fetchone() or {}
                return {
                    "total_reports": int(row.get("total_reports") or 0),
                    "active_reports": int(row.get("active_reports") or 0),
                    "critical_reports": int(row.get("critical_reports") or 0),
                    "suspected_reports": int(row.get("suspected_reports") or 0),
                    "urgent_reports": int(row.get("urgent_reports") or 0),
                    "escalated_reports": int(row.get("escalated_reports") or 0),
                }
        finally:
            connection.close()

    @classmethod
    def _build_anonymized_export_filters(cls, from_date, to_date, emergency_type, severity, status):
        where_clauses = []
        params = []

        if from_date:
            where_clauses.append("submitted_at >= %s")
            params.append(datetime.combine(from_date, datetime.min.time()))
        if to_date:
            where_clauses.append("submitted_at < %s")
            params.append(datetime.combine(to_date + timedelta(days=1), datetime.min.time()))

        if emergency_type and emergency_type.lower() != "all":
            where_clauses.append("emergency_type = %s")
            params.append(emergency_type)
        if severity and severity.lower() != "all":
            where_clauses.append("severity = %s")
            params.append(severity)
        if status and status.lower() != "all":
            where_clauses.append("status = %s")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        return where_sql, params

    @classmethod
    def admin_anonymized_export_count(
        cls,
        from_date=None,
        to_date=None,
        emergency_type="all",
        severity="all",
        status="all",
    ) -> int:
        """Count incident records available for an anonymized export."""
        where_sql, params = cls._build_anonymized_export_filters(
            from_date, to_date, emergency_type, severity, status
        )
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"SELECT COUNT(*) AS record_count FROM emergency_reports {where_sql}",
                    tuple(params),
                )
                row = cursor.fetchone() or {}
                return int(row.get("record_count") or 0)
        finally:
            connection.close()

    @classmethod
    def admin_anonymized_export(
        cls,
        from_date=None,
        to_date=None,
        emergency_type="all",
        severity="all",
        status="all",
    ):
        """Stream approved, non-identifying incident fields for export."""
        where_sql, params = cls._build_anonymized_export_filters(
            from_date, to_date, emergency_type, severity, status
        )
        connection = get_db_connection()
        try:
            with connection.cursor(pymysql.cursors.SSDictCursor) as cursor:
                cursor.execute(
                    f"""
                    SELECT emergency_type, severity, submitted_at,
                           status, is_duplicate
                    FROM emergency_reports
                    {where_sql}
                    ORDER BY submitted_at ASC
                    """,
                    tuple(params),
                )

                used_ids = set()
                while True:
                    row = cursor.fetchone()
                    if row is None:
                        break

                    submitted = row.get("submitted_at")
                    if hasattr(submitted, "strftime"):
                        submitted_month = submitted.strftime("%Y-%m")
                    else:
                        submitted_month = str(submitted or "")[:7]

                    anonymous_id = "INC-" + secrets.token_hex(8).upper()
                    while anonymous_id in used_ids:
                        anonymous_id = "INC-" + secrets.token_hex(8).upper()
                    used_ids.add(anonymous_id)

                    yield {
                        "anonymous_id": anonymous_id,
                        "emergency_type": row.get("emergency_type") or "",
                        "severity": row.get("severity") or "",
                        "submitted_month": submitted_month,
                        "status": row.get("status") or "",
                        "is_duplicate": bool(row.get("is_duplicate")),
                    }
        finally:
            connection.close()

    @classmethod
    def admin_update(cls, report_id: int, status: str, assigned_resources: str = "") -> bool:
        """Update a report status and assigned resources."""
        clean_status = (status or "").strip()
        if clean_status not in cls.STATUS_CHOICES:
            raise ValueError("Please select a valid report status.")
        clean_resources = (assigned_resources or "").strip() or None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                affected = cursor.execute(
                    """
                    UPDATE emergency_reports
                    SET status = %s, assigned_resources = %s
                    WHERE id = %s
                    """,
                    (clean_status, clean_resources, report_id),
                )
            connection.commit()
            return affected > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @classmethod
    def admin_delete(cls, report_id: int) -> bool:
        """Delete an emergency report."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                affected = cursor.execute(
                    "DELETE FROM emergency_reports WHERE id = %s", (report_id,)
                )
            connection.commit()
            return affected > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
