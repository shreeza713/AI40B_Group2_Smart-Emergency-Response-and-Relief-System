from datetime import datetime
from uuid import uuid4

from app.models.basemodel import BaseModel
from app.models.database import Database
from app.models.mediamodel import ReportMedia
from app.models.sosmodel import DEFAULT_LOCATION, TYPE_LABELS


class Report(BaseModel):
    @property
    def table(self):
        return "reports"

    def __init__(self, emergency_type=None, description=None, media=None):
        self.id = None
        self.ref = None
        self.emergency_type = emergency_type
        self.description = description or ""
        self.place = DEFAULT_LOCATION["place"]
        self.lat = DEFAULT_LOCATION["lat"]
        self.lng = DEFAULT_LOCATION["lng"]
        self.created_at = None
        self._media = media

    @property
    def type_label(self):
        return TYPE_LABELS.get(self.emergency_type, "Not sure")

    @property
    def time(self):
        if not self.created_at:
            return ""
        return self.created_at.strftime("%Y-%m-%d %H:%M:%S")

    @property
    def media(self):
        if self._media is None:
            self._media = ReportMedia.for_report(self.id)
        return self._media

    @classmethod
    def from_row(cls, row):
        report = cls(row["emergency_type"], row["description"])
        report.id = row["id"]
        report.ref = row["ref"]
        report.place = row["place"]
        report.lat = float(row["lat"])
        report.lng = float(row["lng"])
        report.created_at = row["created_at"]
        report._media = None
        return report

    def save(self):
        if self.emergency_type not in TYPE_LABELS:
            self.emergency_type = "not-sure"
        self.ref = uuid4().hex[:8].upper()
        self.created_at = datetime.now().replace(microsecond=0)
        db = Database()
        self.id = db.execute(
            "INSERT INTO reports (ref, emergency_type, description, place, lat, lng, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                self.ref,
                self.emergency_type,
                self.description,
                self.place,
                self.lat,
                self.lng,
                self.created_at,
            ),
        )
        db.close()
        for item in self._media or []:
            media = ReportMedia(
                item["kind"],
                item["filename"],
                item["size"],
                item["compressed"],
            )
            media.save(self.id)
        return self

    @classmethod
    def find_by_ref(cls, ref):
        row = cls().find_by("ref", ref)
        return cls.from_row(row) if row else None

    @classmethod
    def all(cls):
        rows = cls().find_all("created_at DESC, id DESC")
        return [cls.from_row(row) for row in rows]
