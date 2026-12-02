"""Service layer for Story 1.2 security, consent, and deletion state."""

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
    """Return the template context dictionary for the security page."""
    enabled_count = sum(1 for item in CONSENTS if item["enabled"])
    return {
        "encrypted_channels": ENCRYPTED_CHANNELS,
        "consents": CONSENTS,
        "enabled_consents_count": enabled_count,
        "deletion_request": DELETION_REQUEST,
        "show_policy": show_policy,
    }


def update_consents(form_data):
    """Save or revoke third-party sharing consents from submitted form data."""
    action = form_data.get("action", "save")
    if action == "revoke_all":
        for item in CONSENTS:
            item["enabled"] = False
        return "All third-party sharing consents revoked."

    for item in CONSENTS:
        item["enabled"] = form_data.get(item["key"]) == "on"
    return "Third-party consent preferences saved."


def process_deletion_request(form_data):
    """Submit or cancel an account & data deletion request. Returns (ok, message)."""
    action = form_data.get("action", "submit_deletion")
    if action == "cancel_deletion":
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
