"""In-memory data and helpers for Feature 2.4: Report without internet.

Supports offline form reports, SMS reports, verification marking, battery-saver
preferences, and syncing queued reports when the connection returns.
"""

from datetime import datetime
import secrets

_REPORTS = {}
_PREFERENCES = {}
_REF_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

VERIFICATION_STATUS = "Pending Verification"


class OfflineReportData:
    """In-memory offline report store and helpers."""

    REPORTS = _REPORTS
    PREFERENCES = _PREFERENCES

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

    SOURCE_LABELS = {
        "offline": "Offline form",
        "sms": "SMS",
    }

    MIN_DESCRIPTION_LENGTH = 15
    MAX_DESCRIPTION_LENGTH = 3000
    MAX_LOCATION_LENGTH = 255
    MAX_MESSAGE_LENGTH = 1000

    @classmethod
    def validate_payload(cls, emergency_type: str, location: str, description: str):
        """Validate an offline report payload and return (ok, cleaned, error)."""
        clean_type = (emergency_type or "").strip()
        clean_location = (location or "").strip()
        clean_description = (description or "").strip()

        if clean_type not in cls.EMERGENCY_TYPES:
            return False, None, "Please select a valid emergency type."

        if not clean_location:
            return False, None, "Please enter the emergency location."

        if len(clean_location) > cls.MAX_LOCATION_LENGTH:
            return (
                False,
                None,
                f"Location cannot exceed {cls.MAX_LOCATION_LENGTH} characters.",
            )

        if not clean_description:
            return False, None, "Please describe the emergency."

        if len(clean_description) < cls.MIN_DESCRIPTION_LENGTH:
            return (
                False,
                None,
                "Description must be at least "
                f"{cls.MIN_DESCRIPTION_LENGTH} characters long.",
            )

        if len(clean_description) > cls.MAX_DESCRIPTION_LENGTH:
            return (
                False,
                None,
                f"Description cannot exceed {cls.MAX_DESCRIPTION_LENGTH} characters.",
            )

        return (
            True,
            {
                "emergency_type": clean_type,
                "location": clean_location,
                "description": clean_description,
            },
            None,
        )

    @staticmethod
    def generate_reference_id() -> str:
        """Generate a readable offline report reference like OFF-2026-A7K9M2Q4."""
        code = "".join(secrets.choice(_REF_ALPHABET) for _ in range(8))
        return f"OFF-{datetime.now():%Y}-{code}"

    @classmethod
    def create_report(
        cls,
        user_id,
        emergency_type: str,
        location: str,
        description: str,
        source: str = "offline",
        contact_phone: str = "",
        synced: bool = False,
    ) -> dict:
        """Store one offline/SMS report marked as Pending Verification."""
        if source not in cls.SOURCE_LABELS:
            source = "offline"

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        reference_id = cls.generate_reference_id()
        while reference_id in cls.REPORTS:
            reference_id = cls.generate_reference_id()

        report = {
            "reference_id": reference_id,
            "user_id": user_id,
            "emergency_type": emergency_type,
            "location": location,
            "description": description,
            "source": source,
            "source_label": cls.SOURCE_LABELS[source],
            "contact_phone": (contact_phone or "").strip(),
            "status": VERIFICATION_STATUS,
            "verification_status": VERIFICATION_STATUS,
            "synced": bool(synced),
            "synced_at": timestamp if synced else None,
            "created_at": timestamp,
        }
        cls.REPORTS[reference_id] = report
        return report

    @classmethod
    def parse_sms_message(cls, message: str) -> dict:
        """Parse an SMS body like 'TYPE: Fire / LOCATION: ... / DETAIL: ...'."""
        text = (message or "").strip()
        emergency_type = "Other"
        location = ""
        detail_lines = []

        for line in text.splitlines():
            stripped = line.strip()
            upper = stripped.upper()
            if upper == "RESPONZA EMERGENCY":
                continue
            if upper.startswith("TYPE:"):
                candidate = stripped.split(":", 1)[1].strip()
                if candidate in cls.EMERGENCY_TYPES:
                    emergency_type = candidate
            elif upper.startswith("LOCATION:"):
                location = stripped.split(":", 1)[1].strip()
            elif upper.startswith("DETAIL:"):
                detail_lines.append(stripped.split(":", 1)[1].strip())
            else:
                detail_lines.append(stripped)

        description = " ".join(part for part in detail_lines if part).strip()
        if not description:
            description = text
        return {
            "emergency_type": emergency_type,
            "location": location,
            "description": description,
        }

    @classmethod
    def create_sms_report(
        cls,
        user_id,
        message: str,
        contact_phone: str = "",
        synced: bool = True,
    ):
        """Create a report from an SMS message body."""
        text = (message or "").strip()
        if not text:
            return None, "Please enter the SMS report message."

        if len(text) > cls.MAX_MESSAGE_LENGTH:
            return None, f"SMS message cannot exceed {cls.MAX_MESSAGE_LENGTH} characters."

        parsed = cls.parse_sms_message(text)
        raw_location = parsed["location"]
        if raw_location.strip().lower() in {"", "<your location>"}:
            raw_location = "Location not specified in SMS"
        description = parsed["description"]

        placeholders = {
            "please describe your emergency and assistance needed.",
            "<your location>",
        }
        if description.lower() in placeholders:
            return (
                None,
                "Please replace the placeholder text with your emergency details before recording the SMS report.",
            )

        if len(description) < cls.MIN_DESCRIPTION_LENGTH:
            return (
                None,
                "SMS message must contain at least "
                f"{cls.MIN_DESCRIPTION_LENGTH} characters of emergency details.",
            )

        report = cls.create_report(
            user_id=user_id,
            emergency_type=parsed["emergency_type"],
            location=raw_location,
            description=description,
            source="sms",
            contact_phone=contact_phone,
            synced=synced,
        )
        return report, None

    @classmethod
    def sync_pending(cls, user_id, queued_reports=None):
        """Sync queued offline reports, or mark existing ones synced.

        Returns (synced_reports, errors).
        """
        synced_reports = []
        errors = []

        if queued_reports is not None:
            for index, item in enumerate(queued_reports):
                if not isinstance(item, dict):
                    errors.append(f"Queued report {index + 1} is invalid.")
                    continue
                ok, cleaned, error = cls.validate_payload(
                    item.get("emergency_type", ""),
                    item.get("location", ""),
                    item.get("description", ""),
                )
                if not ok:
                    errors.append(f"Queued report {index + 1}: {error}")
                    continue
                report = cls.create_report(
                    user_id=user_id,
                    emergency_type=cleaned["emergency_type"],
                    location=cleaned["location"],
                    description=cleaned["description"],
                    source="offline",
                    contact_phone=item.get("contact_phone", ""),
                    synced=True,
                )
                synced_reports.append(report)
            return synced_reports, errors

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for report in cls.REPORTS.values():
            if report.get("user_id") == user_id and not report.get("synced"):
                report["synced"] = True
                report["synced_at"] = now
                synced_reports.append(report)
        return synced_reports, errors

    @classmethod
    def list_for_user(cls, user_id) -> list:
        """Return reports for one user, newest first."""
        reports = [
            report
            for report in cls.REPORTS.values()
            if report.get("user_id") == user_id
        ]
        reports.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        return reports

    @classmethod
    def get_battery_saver(cls, user_id) -> bool:
        """Return whether battery-saver mode is on for this user."""
        return bool(cls.PREFERENCES.get(user_id, False))

    @classmethod
    def set_battery_saver(cls, user_id, enabled: bool) -> bool:
        """Save the battery-saver preference and return the new value."""
        cls.PREFERENCES[user_id] = bool(enabled)
        return cls.PREFERENCES[user_id]

    @classmethod
    def build_sms_message(
        cls,
        emergency_type: str = "",
        location: str = "",
        description: str = "",
    ) -> str:
        """Build a prefilled SMS body for the device messaging app."""
        etype = emergency_type or "Other"
        loc = location or "<your location>"
        detail = description or "Please describe your emergency and assistance needed."
        return (
            "RESPONZA EMERGENCY\n"
            f"TYPE: {etype}\n"
            f"LOCATION: {loc}\n"
            f"DETAIL: {detail}"
        )
