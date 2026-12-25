"""Response-time metric model and query helpers.

Each row records one emergency incident: when it was reported, when the
response started, and which region / incident type it belongs to.
"""

from datetime import datetime, time, timedelta

from .metricsbase import BaseModel, db


def format_duration(seconds):
    """Format a duration in seconds as mm:ss (or --:-- when unknown)."""
    if seconds is None:
        return "--:--"
    total = max(0, int(round(seconds)))
    minutes, secs = divmod(total, 60)
    return f"{minutes:02d}:{secs:02d}"


def parse_date(value):
    """Parse an ISO date string (YYYY-MM-DD) and return a date or None."""
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


class ResponseTimeMetric(BaseModel):
    __tablename__ = "response_time_metrics"

    region_id = db.Column(
        db.Integer, db.ForeignKey("regions.id"), nullable=False, index=True
    )
    incident_type_id = db.Column(
        db.Integer, db.ForeignKey("incident_types.id"), nullable=False, index=True
    )
    reported_at = db.Column(db.DateTime, nullable=False, index=True)
    responded_at = db.Column(db.DateTime, nullable=True)

    region = db.relationship("Region", back_populates="metrics")
    incident_type = db.relationship("IncidentType", back_populates="metrics")

    @property
    def response_seconds(self):
        """Seconds between the report and the first response."""
        if self.reported_at is None or self.responded_at is None:
            return None
        delta = (self.responded_at - self.reported_at).total_seconds()
        return max(0, int(round(delta)))

    @classmethod
    def build_query(
        cls,
        start=None,
        end=None,
        region_id=None,
        incident_type_id=None,
    ):
        """Return a select statement filtered by the given criteria."""
        stmt = db.select(cls).where(cls.responded_at.is_not(None))
        if start is not None:
            stmt = stmt.where(cls.reported_at >= datetime.combine(start, time.min))
        if end is not None:
            end_limit = datetime.combine(end + timedelta(days=1), time.min)
            stmt = stmt.where(cls.reported_at < end_limit)
        if region_id:
            stmt = stmt.where(cls.region_id == int(region_id))
        if incident_type_id:
            stmt = stmt.where(cls.incident_type_id == int(incident_type_id))
        return stmt.order_by(cls.reported_at.asc(), cls.id.asc())

    @classmethod
    def filtered(
        cls,
        start=None,
        end=None,
        region_id=None,
        incident_type_id=None,
    ):
        stmt = cls.build_query(
            start=start,
            end=end,
            region_id=region_id,
            incident_type_id=incident_type_id,
        )
        return db.session.scalars(stmt).all()

    @staticmethod
    def _period_key(value, group):
        if group == "week":
            iso = value.isocalendar()
            return f"{iso[0]}-W{iso[1]:02d}"
        if group == "month":
            return value.strftime("%Y-%m")
        return value.strftime("%Y-%m-%d")

    @classmethod
    def summarize(
        cls,
        start=None,
        end=None,
        region_id=None,
        incident_type_id=None,
        group="day",
    ):
        """Calculate the overall average and the trend grouped by period."""
        if group not in ("day", "week", "month"):
            group = "day"

        rows = cls.filtered(
            start=start,
            end=end,
            region_id=region_id,
            incident_type_id=incident_type_id,
        )

        seconds = [row.response_seconds for row in rows if row.response_seconds is not None]
        average_seconds = (
            round(sum(seconds) / len(seconds)) if seconds else None
        )

        buckets = {}
        for row in rows:
            value = row.response_seconds
            if value is None:
                continue
            key = cls._period_key(row.reported_at, group)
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
            "group": group,
            "trend": trend,
            "labels": [item["period"] for item in trend],
            "values": [item["average_seconds"] for item in trend],
        }


# Friendly alias for code that prefers the full CamelCase name.
ResponseTimeMetricModel = ResponseTimeMetric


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


def seed_reference_data():
    """Add the default regions and incident types when the tables are empty."""
    from .incident_type import IncidentType
    from .region import Region

    if not db.session.scalars(db.select(Region.id).limit(1)).first():
        for name in DEFAULT_REGIONS:
            db.session.add(Region(name=name))

    if not db.session.scalars(db.select(IncidentType.id).limit(1)).first():
        for name in DEFAULT_INCIDENT_TYPES:
            db.session.add(IncidentType(name=name))

    db.session.commit()
