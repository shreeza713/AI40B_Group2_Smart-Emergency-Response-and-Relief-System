from datetime import datetime
from uuid import uuid4

from app.models.basemodel import BaseModel
from app.models.database import Database

EMERGENCY_TYPES = [
    ("medical", "Medical"),
    ("fire", "Fire"),
    ("accident", "Accident"),
    ("crime", "Crime / Police"),
    ("disaster", "Earthquake / Flood"),
    ("not-sure", "Not sure"),
]
TYPE_LABELS = dict(EMERGENCY_TYPES)
TRIGGER_WORDS = ["help", "sos", "emergency", "bachau", "madat"]
DEFAULT_LOCATION = {
    "place": "Jhamsikhel, Ward 3",
    "lat": 27.6710,
    "lng": 85.3070,
}


def heard_trigger(command):
    text = (command or "").lower()
    return any(word in text for word in TRIGGER_WORDS)


def voice_summary(label, command, place, lat, lng, time):
    return (
        f"Voice SOS for {label}. "
        f'Heard: "{command}". '
        f"Location: {place} ({lat:.4f} N, {lng:.4f} E). "
        f"Time: {time}."
    )


class SosAlert(BaseModel):
    @property
    def table(self):
        return "sos_alerts"

    def __init__(self, emergency_type=None, mode="tap", command=""):
        self.id = None
        self.ref = None
        self.emergency_type = emergency_type
        self.mode = mode
        self.command = command
        self.place = DEFAULT_LOCATION["place"]
        self.lat = DEFAULT_LOCATION["lat"]
        self.lng = DEFAULT_LOCATION["lng"]
        self.summary = None
        self.created_at = None

    @property
    def type_label(self):
        return TYPE_LABELS.get(self.emergency_type, "Not sure")

    @property
    def time(self):
        if not self.created_at:
            return ""
        return self.created_at.strftime("%Y-%m-%d %H:%M:%S")

    @classmethod
    def from_row(cls, row):
        alert = cls(row["emergency_type"], row["mode"], row["command"] or "")
        alert.id = row["id"]
        alert.ref = row["ref"]
        alert.place = row["place"]
        alert.lat = float(row["lat"])
        alert.lng = float(row["lng"])
        alert.summary = row["summary"]
        alert.created_at = row["created_at"]
        return alert

    def save(self):
        if self.emergency_type not in TYPE_LABELS:
            self.emergency_type = "not-sure"
        if self.mode not in ("tap", "voice", "silent"):
            self.mode = "tap"
        self.ref = uuid4().hex[:8].upper()
        self.created_at = datetime.now().replace(microsecond=0)
        if self.mode == "voice":
            self.summary = voice_summary(
                self.type_label,
                self.command,
                self.place,
                self.lat,
                self.lng,
                self.time,
            )
        db = Database()
        self.id = db.execute(
            "INSERT INTO sos_alerts (ref, emergency_type, mode, place, lat, lng, command, summary, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                self.ref,
                self.emergency_type,
                self.mode,
                self.place,
                self.lat,
                self.lng,
                self.command,
                self.summary,
                self.created_at,
            ),
        )
        db.close()
        return self

    @classmethod
    def find_by_ref(cls, ref):
        row = cls().find_by("ref", ref)
        return cls.from_row(row) if row else None
