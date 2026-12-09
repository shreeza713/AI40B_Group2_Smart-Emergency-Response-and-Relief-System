"""Emergency request tracking store (in memory, no ORM)."""

from datetime import datetime

class TrackingModel:
    """Sample emergency requests and their status update rules."""

    STATUSES = [
        "Reported",
        "Dispatched",
        "En Route",
        "Arrived",
        "Resolved",
    ]

    REQUESTS = {
        "RZ1001": {
            "victim": "Sashank Joshi",
            "emergency_type": "Medical Emergency",
            "location": "Kathmandu",
            "status": "Dispatched",
            "eta": "20 minutes",
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "history": [
                {"status": "Reported", "time": "10:00 AM"},
                {"status": "Dispatched", "time": "10:10 AM"},
            ],
            "notifications": [
                "Your emergency request has been reported.",
                "A responder has been dispatched.",
            ],
        },
    }

    @classmethod
    def get(cls, request_id: str):
        """Return one emergency request, or None when unknown."""
        return cls.REQUESTS.get(request_id)

    @classmethod
    def update(cls, request_id: str, new_status: str, new_eta: str = ""):
        """Apply a status / ETA update and return the request, or None."""
        emergency = cls.REQUESTS.get(request_id)
        if emergency is None or new_status not in cls.STATUSES:
            return None

        status_changed = new_status != emergency["status"]
        eta_changed = bool(new_eta) and new_eta != emergency["eta"]

        if status_changed:
            emergency["status"] = new_status
            emergency["history"].append({
                "status": new_status,
                "time": datetime.now().strftime("%I:%M %p"),
            })
            emergency["notifications"].append(
                f"Your emergency request status changed to {new_status}."
            )

        if eta_changed:
            emergency["eta"] = new_eta
            emergency["notifications"].append(
                f"Your estimated arrival time changed to {new_eta}."
            )

        emergency["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        return emergency
