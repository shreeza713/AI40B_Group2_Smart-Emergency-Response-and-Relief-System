"""Data and helpers for the Incident queue and incident detail view."""

from datetime import datetime, timedelta


class IncidentsData:
    """Incident queue dataset and live-timer helpers."""

    REPORTED_AT = datetime.now() - timedelta(minutes=6, seconds=42)

    INCIDENTS = {
        "014": {
            "id": "014",
            "title": "Building collapse — Thamel",
            "category": "Building collapse",
            "reference": "RZ-20260928-014",
            "severity": "Critical · Live",
            "location": "Thamel, Kathmandu",
            "stats": [
                {"value": "6:42", "label": "Time since report", "accent": "coral", "live": True},
                {"value": "4", "label": "Units dispatched", "accent": "green"},
                {"value": "4–6", "label": "People believed trapped", "accent": "amber"},
            ],
            "timeline": [
                {"time": "14:02", "title": "Report received", "detail": "Submitted via mobile report, photo attached"},
                {"time": "14:03", "title": "Dispatch confirmed", "detail": "Rescue R-02, Fire F-04, Ambulance A-12, A-03"},
                {"time": "14:06", "title": "First unit on site", "detail": "Rescue R-02 · perimeter set"},
                {"time": "14:08", "title": "Search underway", "detail": "Ground floor access confirmed passable"},
            ],
            "units": [
                {"name": "Rescue team R-02", "detail": "On site · search & extraction", "status": "On site", "tone": "onsite"},
                {"name": "Fire unit F-04", "detail": "On site · structural support", "status": "On site", "tone": "onsite"},
                {"name": "Ambulance A-12", "detail": "90 sec out", "status": "En route", "tone": "enroute"},
                {"name": "Ambulance A-03", "detail": "Staging at Thamel Chowk", "status": "Staged", "tone": "staged"},
            ],
            "actions": [
                {"label": "Escalate to Level 2", "style": "coral", "toast": "Escalated to Level 2 — regional command notified"},
                {"label": "Message all units", "style": "navy", "toast": "Broadcast message sent to all 4 units"},
                {"label": "Close incident", "style": "outline", "toast": "Closure request sent to duty supervisor"},
            ],
        },
    }

    @classmethod
    def get_incidents(cls) -> list:
        """Return every incident for the queue page."""
        return list(cls.INCIDENTS.values())

    @classmethod
    def get_incident(cls, incident_id: str):
        """Return one incident, or None when the id is unknown."""
        return cls.INCIDENTS.get(incident_id)

    @classmethod
    def get_elapsed_seconds(cls) -> int:
        """Seconds since the active incident was reported."""
        return int((datetime.now() - cls.REPORTED_AT).total_seconds())

    @classmethod
    def get_reported_ago(cls) -> int:
        """Whole minutes since the report, never below 1."""
        return max(1, round(cls.get_elapsed_seconds() / 60))

    @staticmethod
    def format_elapsed(total_seconds: int) -> str:
        """Format seconds as m:ss for the live timer card."""
        return f"{total_seconds // 60}:{total_seconds % 60:02d}"


# Backwards-compatible module-level names.
INCIDENTS = IncidentsData.INCIDENTS
REPORTED_AT = IncidentsData.REPORTED_AT
get_incidents = IncidentsData.get_incidents
get_incident = IncidentsData.get_incident
get_elapsed_seconds = IncidentsData.get_elapsed_seconds
get_reported_ago = IncidentsData.get_reported_ago
format_elapsed = IncidentsData.format_elapsed
