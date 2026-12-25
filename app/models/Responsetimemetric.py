"""Raw MySQL response-time metric model and query helpers."""

from datetime import date, datetime, time, timedelta
from math import ceil, floor

from app.models.metricsbase import MetricsBaseModel
from app.utils.db import Database, get_db_connection


DEFAULT_REGIONS = (
    "Kathmandu",
    "Lalitpur",
    "Bhaktapur",
)

DEFAULT_INCIDENT_TYPES = (
    "Fire",
    "Medical Emergency",
    "Road Accident",
    "Flood",
    "Landslide",
    "Earthquake",
)


def format_duration(seconds):
    if seconds is None:
        return "--:--"
    total = max(0, int(round(seconds)))
    minutes, secs = divmod(total, 60)
    return f"{minutes:02d}:{secs:02d}"


def parse_date(value):
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def _coerce_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return parse_date(value)


def _coerce_datetime(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, time.min)
    text = str(value).strip()
    if not text:
        return None
    for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, pattern)
        except ValueError:
            continue
    raise ValueError("Invalid date or time value.")


def _to_int(value):
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _response_seconds(reported_at, responded_at):
    if reported_at is None or responded_at is None:
        return None
    return max(0, int(round((responded_at - reported_at).total_seconds())))


def _percentile(ordered_values, fraction):
    if not ordered_values:
        return None
    if len(ordered_values) == 1:
        return int(ordered_values[0])
    position = (len(ordered_values) - 1) * fraction
    lower = int(floor(position))
    upper = int(ceil(position))
    if lower == upper:
        return int(ordered_values[lower])
    weight = position - lower
    value = ordered_values[lower] * (1 - weight) + ordered_values[upper] * weight
    return int(round(value))


class ResponseTimeMetric(MetricsBaseModel):
    table_name = "response_time_metrics"

    @staticmethod
    def ensure_schema():
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS regions (
                        id INT NOT NULL AUTO_INCREMENT,
                        name VARCHAR(120) NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        UNIQUE KEY uq_regions_name (name)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    COLLATE=utf8mb4_unicode_ci
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS incident_types (
                        id INT NOT NULL AUTO_INCREMENT,
                        name VARCHAR(80) NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        UNIQUE KEY uq_incident_types_name (name)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    COLLATE=utf8mb4_unicode_ci
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS response_time_metrics (
                        id INT NOT NULL AUTO_INCREMENT,
                        region_id INT NOT NULL,
                        incident_type_id INT NOT NULL,
                        reported_at DATETIME NOT NULL,
                        responded_at DATETIME NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        KEY idx_rtm_reported_at (reported_at),
                        KEY idx_rtm_region_id (region_id),
                        KEY idx_rtm_incident_type_id (incident_type_id),
                        CONSTRAINT fk_rtm_region
                            FOREIGN KEY (region_id) REFERENCES regions (id)
                            ON DELETE CASCADE ON UPDATE CASCADE,
                        CONSTRAINT fk_rtm_incident_type
                            FOREIGN KEY (incident_type_id)
                            REFERENCES incident_types (id)
                            ON DELETE CASCADE ON UPDATE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    COLLATE=utf8mb4_unicode_ci
                    """
                )

                for index_name, column in (
                    ("idx_rtm_reported_at", "reported_at"),
                    ("idx_rtm_region_id", "region_id"),
                    ("idx_rtm_incident_type_id", "incident_type_id"),
                ):
                    cursor.execute(
                        "SHOW INDEX FROM response_time_metrics "
                        "WHERE Key_name = %s",
                        (index_name,),
                    )
                    if not cursor.fetchone():
                        cursor.execute(
                            f"ALTER TABLE response_time_metrics "
                            f"ADD INDEX {index_name} ({column})"
                        )

                for constraint_name, column, table in (
                    (
                        "fk_rtm_region",
                        "region_id",
                        "regions",
                    ),
                    (
                        "fk_rtm_incident_type",
                        "incident_type_id",
                        "incident_types",
                    ),
                ):
                    cursor.execute(
                        """
                        SELECT 1
                        FROM information_schema.TABLE_CONSTRAINTS
                        WHERE CONSTRAINT_SCHEMA = DATABASE()
                          AND TABLE_NAME = 'response_time_metrics'
                          AND CONSTRAINT_NAME = %s
                          AND CONSTRAINT_TYPE = 'FOREIGN KEY'
                        """,
                        (constraint_name,),
                    )
                    if not cursor.fetchone():
                        cursor.execute(
                            f"ALTER TABLE response_time_metrics "
                            f"ADD CONSTRAINT {constraint_name} "
                            f"FOREIGN KEY ({column}) REFERENCES {table} (id) "
                            f"ON DELETE CASCADE ON UPDATE CASCADE"
                        )
            connection.commit()
        finally:
            connection.close()

    @staticmethod
    def seed_reference_data():
        ResponseTimeMetric.ensure_schema()
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                for name in DEFAULT_REGIONS:
                    cursor.execute(
                        "INSERT IGNORE INTO regions (name) VALUES (%s)",
                        (name,),
                    )
                for name in DEFAULT_INCIDENT_TYPES:
                    cursor.execute(
                        "INSERT IGNORE INTO incident_types (name) VALUES (%s)",
                        (name,),
                    )
            connection.commit()
        finally:
            connection.close()

    @classmethod
    def create(cls, region_id, incident_type_id, reported_at, responded_at=None):
        clean_region = _to_int(region_id)
        clean_type = _to_int(incident_type_id)
        report_time = _coerce_datetime(reported_at)
        response_time = _coerce_datetime(responded_at)

        if not clean_region or not clean_type:
            raise ValueError("Region and incident type are required.")
        if report_time is None:
            raise ValueError("Reported time is required.")

        return Database.insert(
            """
            INSERT INTO response_time_metrics (
                region_id, incident_type_id, reported_at, responded_at
            )
            VALUES (%s, %s, %s, %s)
            """,
            (clean_region, clean_type, report_time, response_time),
        )

    @classmethod
    def _where_clause(
        cls,
        start=None,
        end=None,
        region_id=None,
        incident_type_id=None,
        alias="",
    ):
        prefix = f"{alias}." if alias else ""
        conditions = [f"{prefix}responded_at IS NOT NULL"]
        params = []

        start_date = _coerce_date(start)
        end_date = _coerce_date(end)

        if start_date is not None:
            conditions.append(f"{prefix}reported_at >= %s")
            params.append(datetime.combine(start_date, time.min))

        if end_date is not None:
            end_limit = datetime.combine(end_date + timedelta(days=1), time.min)
            conditions.append(f"{prefix}reported_at < %s")
            params.append(end_limit)

        clean_region = _to_int(region_id)
        if clean_region:
            conditions.append(f"{prefix}region_id = %s")
            params.append(clean_region)

        clean_type = _to_int(incident_type_id)
        if clean_type:
            conditions.append(f"{prefix}incident_type_id = %s")
            params.append(clean_type)

        return " AND ".join(conditions), tuple(params)

    @staticmethod
    def _prepare_row(row):
        item = dict(row)
        item["response_seconds"] = _response_seconds(
            item.get("reported_at"),
            item.get("responded_at"),
        )
        return item

    @staticmethod
    def _prepare_detailed_row(row):
        item = dict(row)
        item["response_seconds"] = _response_seconds(
            item.get("reported_at"),
            item.get("responded_at"),
        )
        item["response_display"] = format_duration(item["response_seconds"])
        return item

    @classmethod
    def filtered(
        cls,
        start=None,
        end=None,
        region_id=None,
        incident_type_id=None,
    ):
        where_sql, params = cls._where_clause(
            start=start,
            end=end,
            region_id=region_id,
            incident_type_id=incident_type_id,
        )
        rows = Database.fetch_all(
            f"""
            SELECT id, region_id, incident_type_id, reported_at,
                   responded_at, created_at
            FROM response_time_metrics
            WHERE {where_sql}
            ORDER BY reported_at ASC, id ASC
            """,
            params,
        )
        return [cls._prepare_row(row) for row in rows]

    @classmethod
    def list_detailed(
        cls,
        start=None,
        end=None,
        region_id=None,
        incident_type_id=None,
        limit=None,
    ):
        where_sql, params = cls._where_clause(
            start=start,
            end=end,
            region_id=region_id,
            incident_type_id=incident_type_id,
            alias="m",
        )
        sql = f"""
            SELECT m.id, m.region_id, r.name AS region_name,
                   m.incident_type_id, it.name AS incident_type_name,
                   m.reported_at, m.responded_at, m.created_at
            FROM response_time_metrics m
            INNER JOIN regions r ON r.id = m.region_id
            INNER JOIN incident_types it ON it.id = m.incident_type_id
            WHERE {where_sql}
            ORDER BY m.reported_at DESC, m.id DESC
        """
        safe_limit = _to_int(limit)
        if safe_limit and safe_limit > 0:
            sql += " LIMIT %s"
            params = params + (safe_limit,)

        rows = Database.fetch_all(sql, params)
        return [cls._prepare_detailed_row(row) for row in rows]

    @staticmethod
    def _period_key(value, group):
        if group == "week":
            iso = value.isocalendar()
            return f"{iso[0]}-W{iso[1]:02d}"
        if group == "month":
            return value.strftime("%Y-%m")
        return value.strftime("%Y-%m-%d")

    @staticmethod
    def _recent_item(row):
        reported_at = row.get("reported_at")
        responded_at = row.get("responded_at")
        return {
            "id": row.get("id"),
            "region_id": row.get("region_id"),
            "region_name": row.get("region_name") or "Unknown region",
            "incident_type_id": row.get("incident_type_id"),
            "incident_type_name": row.get("incident_type_name") or "Unknown type",
            "reported_at": (
                reported_at.strftime("%Y-%m-%d %H:%M")
                if reported_at
                else ""
            ),
            "responded_at": (
                responded_at.strftime("%Y-%m-%d %H:%M")
                if responded_at
                else ""
            ),
            "response_seconds": row.get("response_seconds"),
            "response_display": format_duration(row.get("response_seconds")),
        }

    @staticmethod
    def _breakdown(rows, id_key, name_key, total_count):
        groups = {}
        for row in rows:
            seconds = row.get("response_seconds")
            if seconds is None:
                continue
            key = (row.get(id_key), row.get(name_key) or "Unknown")
            bucket = groups.setdefault(
                key,
                {"count": 0, "total": 0, "min": None, "max": None},
            )
            bucket["count"] += 1
            bucket["total"] += seconds
            bucket["min"] = seconds if bucket["min"] is None else min(bucket["min"], seconds)
            bucket["max"] = seconds if bucket["max"] is None else max(bucket["max"], seconds)

        items = []
        for (item_id, name), bucket in groups.items():
            average_seconds = round(bucket["total"] / bucket["count"])
            items.append(
                {
                    "id": item_id,
                    "name": name,
                    "count": bucket["count"],
                    "average_seconds": average_seconds,
                    "average_display": format_duration(average_seconds),
                    "min_seconds": bucket["min"],
                    "max_seconds": bucket["max"],
                    "min_display": format_duration(bucket["min"]),
                    "max_display": format_duration(bucket["max"]),
                    "share": round(bucket["count"] * 100.0 / total_count, 1)
                    if total_count
                    else 0.0,
                }
            )
        items.sort(key=lambda item: (-item["count"], item["name"].lower()))
        return items

    @staticmethod
    def empty_summary(group="day"):
        if group not in ("day", "week", "month"):
            group = "day"
        return {
            "count": 0,
            "average_seconds": None,
            "average": None,
            "average_display": "--:--",
            "average_formatted": "--:--",
            "min_seconds": None,
            "min_display": "--:--",
            "max_seconds": None,
            "max_display": "--:--",
            "fastest_seconds": None,
            "fastest_display": "--:--",
            "slowest_seconds": None,
            "slowest_display": "--:--",
            "median_seconds": None,
            "median_display": "--:--",
            "p90_seconds": None,
            "p90_display": "--:--",
            "group": group,
            "trend": [],
            "labels": [],
            "values": [],
            "by_region": [],
            "by_incident_type": [],
            "recent": [],
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    @classmethod
    def summarize(
        cls,
        start=None,
        end=None,
        region_id=None,
        incident_type_id=None,
        group="day",
    ):
        if group not in ("day", "week", "month"):
            group = "day"

        rows = cls.list_detailed(
            start=start,
            end=end,
            region_id=region_id,
            incident_type_id=incident_type_id,
        )

        seconds = [
            row["response_seconds"]
            for row in rows
            if row["response_seconds"] is not None
        ]
        ordered = sorted(seconds)
        average_seconds = (
            round(sum(seconds) / len(seconds)) if seconds else None
        )
        median_seconds = _percentile(ordered, 0.5)
        p90_seconds = _percentile(ordered, 0.9)
        min_seconds = ordered[0] if ordered else None
        max_seconds = ordered[-1] if ordered else None

        buckets = {}
        for row in rows:
            value = row["response_seconds"]
            if value is None:
                continue
            key = cls._period_key(row["reported_at"], group)
            bucket = buckets.setdefault(key, {"total": 0, "count": 0})
            bucket["total"] += value
            bucket["count"] += 1

        trend = []
        for key in sorted(buckets):
            bucket = buckets[key]
            avg = round(bucket["total"] / bucket["count"])
            trend.append(
                {
                    "period": key,
                    "count": bucket["count"],
                    "average_seconds": avg,
                    "average_display": format_duration(avg),
                }
            )

        return {
            "count": len(seconds),
            "average_seconds": average_seconds,
            "average": average_seconds,
            "average_display": format_duration(average_seconds),
            "average_formatted": format_duration(average_seconds),
            "min_seconds": min_seconds,
            "min_display": format_duration(min_seconds),
            "max_seconds": max_seconds,
            "max_display": format_duration(max_seconds),
            "fastest_seconds": min_seconds,
            "fastest_display": format_duration(min_seconds),
            "slowest_seconds": max_seconds,
            "slowest_display": format_duration(max_seconds),
            "median_seconds": median_seconds,
            "median_display": format_duration(median_seconds),
            "p90_seconds": p90_seconds,
            "p90_display": format_duration(p90_seconds),
            "group": group,
            "trend": trend,
            "labels": [item["period"] for item in trend],
            "values": [item["average_seconds"] for item in trend],
            "by_region": cls._breakdown(
                rows,
                "region_id",
                "region_name",
                len(seconds),
            ),
            "by_incident_type": cls._breakdown(
                rows,
                "incident_type_id",
                "incident_type_name",
                len(seconds),
            ),
            "recent": [cls._recent_item(row) for row in rows[:10]],
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }


ResponseTimeMetricModel = ResponseTimeMetric


def seed_reference_data():
    return ResponseTimeMetric.seed_reference_data()
