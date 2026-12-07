
"""Incidents page routes (/incidents)."""

from flask import Blueprint, render_template

from app.routes.report import get_hazard_reports

incidents_bp = Blueprint(
    "incidents",
    __name__,
    url_prefix="/incidents"
)


@incidents_bp.route("/", strict_slashes=False)
def index():

    hazards = get_hazard_reports()

    pending_hazards = [
        hazard for hazard in hazards
        if hazard.get("status") == "Pending Verification"
    ]

    verified_hazards = [
        hazard for hazard in hazards
        if hazard.get("status") == "Verified"
    ]

    return render_template(
        "incidents.html",
        active_nav="incidents",
        hazard_reports=hazards,
        pending_hazards=pending_hazards,
        verified_hazards=verified_hazards,
    )
