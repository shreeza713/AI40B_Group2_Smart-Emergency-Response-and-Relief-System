from datetime import datetime
from uuid import uuid4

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
    text = command.lower()
    return any(word in text for word in TRIGGER_WORDS)


def make_summary(alert: dict) -> str:
    return (
        f"Voice SOS for {alert['type_label']}. "
        f'Heard: "{alert["command"]}". '
        f"Location: {alert['place']} ({alert['lat']:.4f} N, {alert['lng']:.4f} E). "
        f"Time: {alert['time']}."
    )


def create_sos_alert(etype: str, mode: str, command: str) -> dict:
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
