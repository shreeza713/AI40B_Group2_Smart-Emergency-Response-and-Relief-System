"""In-memory data and helpers for Feature 1.1: SOS by tap, voice, or silent."""

from datetime import datetime
from uuid import uuid4

<<<<<<< HEAD
ALERTS = {}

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


def heard_trigger(command: str) -> bool:
    """Return True if the typed voice command contains a trigger word."""
    text = command.lower()
    return any(word in text for word in TRIGGER_WORDS)


def make_summary(alert: dict) -> str:
    """Build a text summary from a voice SOS alert."""
    return (
        f"Voice SOS for {alert['type_label']}. "
        f'Heard: "{alert["command"]}". '
        f"Location: {alert['place']} ({alert['lat']:.4f} N, {alert['lng']:.4f} E). "
        f"Time: {alert['time']}."
    )


def create_sos_alert(etype: str, mode: str, command: str) -> dict:
    """Create and store a new SOS alert record."""
    if etype not in TYPE_LABELS:
        etype = "not-sure"
    if mode not in ("tap", "voice", "silent"):
        mode = "tap"

    ref = uuid4().hex[:8].upper()
    alert = {
        "ref": ref,
        "type_label": TYPE_LABELS[etype],
        "mode": mode,
        "place": DEFAULT_LOCATION["place"],
        "lat": DEFAULT_LOCATION["lat"],
        "lng": DEFAULT_LOCATION["lng"],
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "command": command,
        "summary": None,
    }
    if mode == "voice":
        alert["summary"] = make_summary(alert)

    ALERTS[ref] = alert
    return alert
=======

class SosData:
    """In-memory SOS alert store and helpers."""

    ALERTS = {}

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

    @classmethod
    def heard_trigger(cls, command: str) -> bool:
        """Return True if the typed voice command contains a trigger word."""
        text = command.lower()
        return any(word in text for word in cls.TRIGGER_WORDS)

    @classmethod
    def make_summary(cls, alert: dict) -> str:
        """Build a text summary from a voice SOS alert."""
        return (
            f"Voice SOS for {alert['type_label']}. "
            f'Heard: "{alert["command"]}". '
            f"Location: {alert['place']} ({alert['lat']:.4f} N, {alert['lng']:.4f} E). "
            f"Time: {alert['time']}."
        )

    @classmethod
    def create_alert(cls, etype: str, mode: str, command: str) -> dict:
        """Create and store a new SOS alert record."""
        if etype not in cls.TYPE_LABELS:
            etype = "not-sure"
        if mode not in ("tap", "voice", "silent"):
            mode = "tap"

        ref = uuid4().hex[:8].upper()
        alert = {
            "ref": ref,
            "type_label": cls.TYPE_LABELS[etype],
            "mode": mode,
            "place": cls.DEFAULT_LOCATION["place"],
            "lat": cls.DEFAULT_LOCATION["lat"],
            "lng": cls.DEFAULT_LOCATION["lng"],
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "command": command,
            "summary": None,
        }
        if mode == "voice":
            alert["summary"] = cls.make_summary(alert)

        cls.ALERTS[ref] = alert
        return alert


# Backwards-compatible module-level names (same objects as the class attributes).
ALERTS = SosData.ALERTS
EMERGENCY_TYPES = SosData.EMERGENCY_TYPES
TYPE_LABELS = SosData.TYPE_LABELS
TRIGGER_WORDS = SosData.TRIGGER_WORDS
DEFAULT_LOCATION = SosData.DEFAULT_LOCATION
heard_trigger = SosData.heard_trigger
make_summary = SosData.make_summary
create_sos_alert = SosData.create_alert
>>>>>>> origin/main
