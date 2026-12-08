<<<<<<< HEAD
"""Data and helpers for Safety Check-in, Emergency Contacts, Alerts, and Help Requests."""
=======
"""Safety Check-in, Emergency Contacts, Alerts, and Help Requests data."""
>>>>>>> origin/main

from collections import defaultdict
from datetime import datetime

<<<<<<< HEAD
CURRENT_USER = {
    "id": "user_001",
    "name": "Marco Reyes",
}

EMERGENCY_SERVICES = [
    {"name": "Nepal Police", "number": "100", "description": "Police emergency assistance"},
    {"name": "Ambulance", "number": "102", "description": "Medical emergency assistance"},
    {"name": "Fire Brigade", "number": "101", "description": "Fire and rescue assistance"},
    {"name": "Disaster Rescue Hotline", "number": "1234", "description": "Disaster emergency assistance"},
    {"name": "Weather and Flood Information", "number": "1155", "description": "Weather and flood information"},
    {"name": "Armed Police Force", "number": "1114", "description": "Rescue assistance"},
]

ALLOWED_HELP_TYPES = [
    "Medical Emergency",
    "Fire",
    "Flood",
    "Earthquake",
    "Accident",
    "Other",
]

checkins = []
emergency_contacts = []
notifications = []
help_requests = []


def record_safe_checkin(region: str) -> dict:
    """Record a 'Mark Myself as Safe' check-in and notify emergency contacts."""
    clean_region = region.strip() or "Kathmandu"
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    checkin = {
        "id": max([item.get("id", 0) for item in checkins], default=0) + 1,
        "user_id": CURRENT_USER["id"],
        "name": CURRENT_USER["name"],
        "status": "Safe",
        "region": clean_region,
        "date": current_time,
    }
    checkins.append(checkin)

    for contact in emergency_contacts:
        notifications.append(
            {
                "user_id": CURRENT_USER["id"],
                "contact_name": contact["name"],
                "phone": contact["phone"],
                "message": f"{CURRENT_USER['name']} has marked themselves SAFE.",
                "date": current_time,
                "status": "Notification recorded",
            }
        )

    return checkin


def add_emergency_contact(name: str, phone: str, relationship: str) -> tuple[bool, str]:
    """Validate and add an emergency contact."""
    if not name.strip() or not phone.strip() or not relationship.strip():
        return False, "Please complete all contact details."

    contact = {
        "id": max([item.get("id", 0) for item in emergency_contacts], default=0) + 1,
        "name": name.strip(),
        "phone": phone.strip(),
        "relationship": relationship.strip(),
    }
    emergency_contacts.append(contact)
    return True, "Emergency contact added successfully!"


def record_help_request(emergency_type: str) -> tuple[bool, str]:
    """Validate and record an emergency help request."""
    if emergency_type not in ALLOWED_HELP_TYPES:
        return False, "Please select a valid emergency type."

    help_requests.append(
        {
            "id": max([item.get("id", 0) for item in help_requests], default=0) + 1,
            "user_id": CURRENT_USER["id"],
            "name": CURRENT_USER["name"],
            "emergency_type": emergency_type,
            "status": "Pending",
            "region": "Kathmandu",
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
    return True, "Your emergency request has been recorded."


def get_user_alerts_context() -> dict:
    """Return notifications, contacts, and check-ins for the current user."""
    user_notifications = [n for n in notifications if n.get("user_id") == CURRENT_USER["id"]]
    user_checkins = [c for c in checkins if c.get("user_id") == CURRENT_USER["id"]]
    user_notifications.reverse()
    user_checkins.reverse()
    return {
        "notifications": user_notifications,
        "contacts": emergency_contacts,
        "checkins": user_checkins,
    }


def get_admin_safety_summary() -> dict:
    """Return latest safe users, region counts, and help requests for Admin."""
    latest = {}
    for item in checkins:
        uid = item.get("user_id")
        if uid is not None and (uid not in latest or item["date"] > latest[uid]["date"]):
            latest[uid] = item

    safe_users = [item for item in latest.values() if item.get("status") == "Safe"]
    region_counts = defaultdict(int)
    for item in safe_users:
        region_counts[item["region"]] += 1

    return {
        "total_safe": len(safe_users),
        "region_counts": dict(region_counts),
        "safe_users": safe_users,
        "help_requests": help_requests,
    }
=======

class SafetyData:
    """In-memory store and helpers for safety check-ins and contacts."""

    CURRENT_USER = {
        "id": "user_001",
        "name": "Marco Reyes",
    }

    EMERGENCY_SERVICES = [
        {"name": "Nepal Police", "number": "100", "description": "Police emergency assistance"},
        {"name": "Ambulance", "number": "102", "description": "Medical emergency assistance"},
        {"name": "Fire Brigade", "number": "101", "description": "Fire and rescue assistance"},
        {"name": "Disaster Rescue Hotline", "number": "1234", "description": "Disaster emergency assistance"},
        {"name": "Weather and Flood Information", "number": "1155", "description": "Weather and flood information"},
        {"name": "Armed Police Force", "number": "1114", "description": "Rescue assistance"},
    ]

    ALLOWED_HELP_TYPES = [
        "Medical Emergency",
        "Fire",
        "Flood",
        "Earthquake",
        "Accident",
        "Other",
    ]

    checkins = []
    emergency_contacts = []
    notifications = []
    help_requests = []

    @classmethod
    def record_safe_checkin(cls, region: str) -> dict:
        """Record a 'Mark Myself as Safe' check-in and notify emergency contacts."""
        clean_region = region.strip() or "Kathmandu"
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        checkin = {
            "id": max([item.get("id", 0) for item in cls.checkins], default=0) + 1,
            "user_id": cls.CURRENT_USER["id"],
            "name": cls.CURRENT_USER["name"],
            "status": "Safe",
            "region": clean_region,
            "date": current_time,
        }
        cls.checkins.append(checkin)

        for contact in cls.emergency_contacts:
            cls.notifications.append(
                {
                    "user_id": cls.CURRENT_USER["id"],
                    "contact_name": contact["name"],
                    "phone": contact["phone"],
                    "message": f"{cls.CURRENT_USER['name']} has marked themselves SAFE.",
                    "date": current_time,
                    "status": "Notification recorded",
                }
            )

        return checkin

    @classmethod
    def add_emergency_contact(cls, name: str, phone: str, relationship: str) -> tuple[bool, str]:
        """Validate and add an emergency contact."""
        if not name.strip() or not phone.strip() or not relationship.strip():
            return False, "Please complete all contact details."

        contact = {
            "id": max([item.get("id", 0) for item in cls.emergency_contacts], default=0) + 1,
            "name": name.strip(),
            "phone": phone.strip(),
            "relationship": relationship.strip(),
        }
        cls.emergency_contacts.append(contact)
        return True, "Emergency contact added successfully!"

    @classmethod
    def record_help_request(cls, emergency_type: str) -> tuple[bool, str]:
        """Validate and record an emergency help request."""
        if emergency_type not in cls.ALLOWED_HELP_TYPES:
            return False, "Please select a valid emergency type."

        cls.help_requests.append(
            {
                "id": max([item.get("id", 0) for item in cls.help_requests], default=0) + 1,
                "user_id": cls.CURRENT_USER["id"],
                "name": cls.CURRENT_USER["name"],
                "emergency_type": emergency_type,
                "status": "Pending",
                "region": "Kathmandu",
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        return True, "Your emergency request has been recorded."

    @classmethod
    def get_user_alerts_context(cls) -> dict:
        """Return notifications, contacts, and check-ins for the current user."""
        user_notifications = [
            n for n in cls.notifications if n.get("user_id") == cls.CURRENT_USER["id"]
        ]
        user_checkins = [
            c for c in cls.checkins if c.get("user_id") == cls.CURRENT_USER["id"]
        ]
        user_notifications.reverse()
        user_checkins.reverse()
        return {
            "notifications": user_notifications,
            "contacts": cls.emergency_contacts,
            "checkins": user_checkins,
        }

    @classmethod
    def get_admin_safety_summary(cls) -> dict:
        """Return latest safe users, region counts, and help requests for Admin."""
        latest = {}
        for item in cls.checkins:
            uid = item.get("user_id")
            if uid is not None and (uid not in latest or item["date"] > latest[uid]["date"]):
                latest[uid] = item

        safe_users = [item for item in latest.values() if item.get("status") == "Safe"]
        region_counts = defaultdict(int)
        for item in safe_users:
            region_counts[item["region"]] += 1

        return {
            "total_safe": len(safe_users),
            "region_counts": dict(region_counts),
            "safe_users": safe_users,
            "help_requests": cls.help_requests,
        }


# Backwards-compatible module-level names (same objects as the class attributes).
CURRENT_USER = SafetyData.CURRENT_USER
EMERGENCY_SERVICES = SafetyData.EMERGENCY_SERVICES
ALLOWED_HELP_TYPES = SafetyData.ALLOWED_HELP_TYPES
checkins = SafetyData.checkins
emergency_contacts = SafetyData.emergency_contacts
notifications = SafetyData.notifications
help_requests = SafetyData.help_requests
record_safe_checkin = SafetyData.record_safe_checkin
add_emergency_contact = SafetyData.add_emergency_contact
record_help_request = SafetyData.record_help_request
get_user_alerts_context = SafetyData.get_user_alerts_context
get_admin_safety_summary = SafetyData.get_admin_safety_summary
>>>>>>> origin/main
