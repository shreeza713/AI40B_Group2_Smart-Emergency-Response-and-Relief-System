

from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import datetime

tracking_bp = Blueprint("tracking", __name__)

# Temporary sample data for testing
emergency_requests = {
    "RZ1001": {
        "victim": "Sashank Joshi",
        "emergency_type": "Medical Emergency",
        "location": "Kathmandu",
        "status": "Dispatched",
        "eta": "20 minutes",
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "history": [
            {"status": "Reported", "time": "10:00 AM"},
            {"status": "Dispatched", "time": "10:10 AM"}
        ],
        "notifications": [
            "Your emergency request has been reported.",
            "A responder has been dispatched."
        ]
    }
}

STATUSES = [
    "Reported",
    "Dispatched",
    "En Route",
    "Arrived",
    "Resolved"
]


@tracking_bp.route("/track-emergency/<request_id>")
def track_emergency(request_id):
    emergency = emergency_requests.get(request_id)

    if not emergency:
        flash("Emergency request not found.", "error")
        return redirect(url_for("dashboard.index"))

    return render_template(
        "track_emergency.html",
        emergency=emergency,
        request_id=request_id,
        statuses=STATUSES
    )


@tracking_bp.route("/update-emergency/<request_id>", methods=["POST"])
def update_emergency(request_id):
    emergency = emergency_requests.get(request_id)

    if not emergency:
        flash("Emergency request not found.", "error")
        return redirect(url_for("dashboard.index"))

    new_status = request.form.get("status")
    new_eta = request.form.get("eta", "").strip()

    if new_status not in STATUSES:
        flash("Invalid emergency status.", "error")
        return redirect(url_for("tracking.track_emergency",
                                 request_id=request_id))

    old_status = emergency["status"]

    if new_status != old_status:
        emergency["status"] = new_status
        current_time = datetime.now().strftime("%I:%M %p")

        emergency["history"].append({
            "status": new_status,
            "time": current_time
        })

        emergency["notifications"].append(
            f"Your emergency request status changed to {new_status}."
        )

    if new_eta:
        emergency["eta"] = new_eta

    emergency["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    flash("Emergency request updated successfully.", "success")

    return redirect(url_for("tracking.track_emergency",
                            request_id=request_id))


"""Route paths for emergency tracking (/track-emergency, /update-emergency)."""

from app.controllers.trackingcontroller import (
    TrackEmergencyView,
    UpdateEmergencyView,
)
from app.routes.base import RouteGroup


class TrackingRoutes(RouteGroup):
    name = "tracking"
    routes = (
        ("/track-emergency/<request_id>", TrackEmergencyView, "track_emergency"),
        ("/update-emergency/<request_id>", UpdateEmergencyView, "update_emergency"),
    )


tracking_bp = TrackingRoutes(__name__).blueprint

