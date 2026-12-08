<<<<<<< HEAD
"""In-memory data and helper functions for the Security page (Story 1.2)."""

from datetime import datetime

ENCRYPTED_CHANNELS = [
    {
        "title": "Live GPS & location logs",
        "detail": "Encrypted in transit and at rest · Active case access only",
        "badge": "Encrypted",
    },
    {
        "title": "Incident reports & messages",
        "detail": "Encrypted emergency submissions and responder threads",
        "badge": "Encrypted",
    },
    {
        "title": "Data protection compliance",
        "detail": "Purpose-limited processing & retention controls active",
        "badge": "Compliant",
    },
]

CONSENTS = [
    {
        "key": "hospitals",
        "title": "Partner hospitals & triage",
        "detail": "Requires explicit opt-in before sharing case details",
        "enabled": False,
    },
    {
        "key": "relief",
        "title": "Verified relief & shelter teams",
        "detail": "Requires explicit opt-in for aid coordination",
        "enabled": False,
    },
    {
        "key": "research",
        "title": "Anonymized disaster summaries",
        "detail": "Requires explicit opt-in for de-identified reporting",
        "enabled": False,
    },
]

DELETION_REQUEST = {
    "requested": False,
    "reason": None,
    "updated_at": None,
}


def get_security_context(show_policy=False):
    """Return data needed to render src/templates/security.html."""
    enabled_count = sum(1 for item in CONSENTS if item["enabled"])
    return {
        "encrypted_channels": ENCRYPTED_CHANNELS,
        "consents": CONSENTS,
        "enabled_consents_count": enabled_count,
        "deletion_request": DELETION_REQUEST,
        "show_policy": show_policy,
    }


def update_consents(form_data):
    """Save or revoke third-party sharing consents from the form."""
    if form_data.get("action") == "revoke_all":
        for item in CONSENTS:
            item["enabled"] = False
        return "All third-party sharing consents revoked."

    for item in CONSENTS:
        item["enabled"] = form_data.get(item["key"]) == "on"
    return "Third-party consent preferences saved."


def process_deletion_request(form_data):
    """Submit or cancel an account & data deletion request. Returns (ok, message)."""
    if form_data.get("action") == "cancel_deletion":
        DELETION_REQUEST["requested"] = False
        DELETION_REQUEST["reason"] = None
        DELETION_REQUEST["updated_at"] = None
        return True, "Account and data deletion request cancelled."

    confirm = form_data.get("confirm_phrase", "").strip()
    reason = form_data.get("reason", "Privacy preferences")

    if confirm != "DELETE":
        return False, "Please type DELETE in capital letters to confirm your deletion request."

    DELETION_REQUEST["requested"] = True
    DELETION_REQUEST["reason"] = reason
    DELETION_REQUEST["updated_at"] = datetime.now().strftime("%I:%M %p")
    return True, "Account and data deletion request submitted."
=======
"""In-memory data and helpers for the Security page (Story 1.2)."""

from datetime import datetime


class SecurityData:
    """Consent, encrypted channel, and deletion request state."""

    ENCRYPTED_CHANNELS = [
        {
            "title": "Live GPS & location logs",
            "detail": "Encrypted in transit and at rest · Active case access only",
            "badge": "Encrypted",
        },
        {
            "title": "Incident reports & messages",
            "detail": "Encrypted emergency submissions and responder threads",
            "badge": "Encrypted",
        },
        {
            "title": "Data protection compliance",
            "detail": "Purpose-limited processing & retention controls active",
            "badge": "Compliant",
        },
    ]

    CONSENTS = [
        {
            "key": "hospitals",
            "title": "Partner hospitals & triage",
            "detail": "Requires explicit opt-in before sharing case details",
            "enabled": False,
        },
        {
            "key": "relief",
            "title": "Verified relief & shelter teams",
            "detail": "Requires explicit opt-in for aid coordination",
            "enabled": False,
        },
        {
            "key": "research",
            "title": "Anonymized disaster summaries",
            "detail": "Requires explicit opt-in for de-identified reporting",
            "enabled": False,
        },
    ]

    DELETION_REQUEST = {
        "requested": False,
        "reason": None,
        "updated_at": None,
    }

    @classmethod
    def get_context(cls, show_policy=False) -> dict:
        """Return data needed to render the security page."""
        enabled_count = sum(1 for item in cls.CONSENTS if item["enabled"])
        return {
            "encrypted_channels": cls.ENCRYPTED_CHANNELS,
            "consents": cls.CONSENTS,
            "enabled_consents_count": enabled_count,
            "deletion_request": cls.DELETION_REQUEST,
            "show_policy": show_policy,
        }

    @classmethod
    def update_consents(cls, form_data):
        """Save or revoke third-party sharing consents from the form."""
        if form_data.get("action") == "revoke_all":
            for item in cls.CONSENTS:
                item["enabled"] = False
            return "All third-party sharing consents revoked."

        for item in cls.CONSENTS:
            item["enabled"] = form_data.get(item["key"]) == "on"
        return "Third-party consent preferences saved."

    @classmethod
    def process_deletion_request(cls, form_data) -> tuple[bool, str]:
        """Submit or cancel an account & data deletion request. Returns (ok, message)."""
        if form_data.get("action") == "cancel_deletion":
            cls.DELETION_REQUEST["requested"] = False
            cls.DELETION_REQUEST["reason"] = None
            cls.DELETION_REQUEST["updated_at"] = None
            return True, "Account and data deletion request cancelled."

        confirm = form_data.get("confirm_phrase", "").strip()
        reason = form_data.get("reason", "Privacy preferences")

        if confirm != "DELETE":
            return False, "Please type DELETE in capital letters to confirm your deletion request."

        cls.DELETION_REQUEST["requested"] = True
        cls.DELETION_REQUEST["reason"] = reason
        cls.DELETION_REQUEST["updated_at"] = datetime.now().strftime("%I:%M %p")
        return True, "Account and data deletion request submitted."


# Backwards-compatible module-level names (same objects as the class attributes).
ENCRYPTED_CHANNELS = SecurityData.ENCRYPTED_CHANNELS
CONSENTS = SecurityData.CONSENTS
DELETION_REQUEST = SecurityData.DELETION_REQUEST
get_security_context = SecurityData.get_context
update_consents = SecurityData.update_consents
process_deletion_request = SecurityData.process_deletion_request
>>>>>>> origin/main
