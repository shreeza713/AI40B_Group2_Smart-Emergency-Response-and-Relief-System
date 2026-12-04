"""Incidents pages (/incidents)."""

from flask import Blueprint, abort, render_template

from app.utils.incidents_data import (
    format_elapsed,
    get_elapsed_seconds,
    get_incident,
    get_incidents,
    get_reported_ago,
)

incidents_bp = Blueprint("incidents", __name__, url_prefix="/incidents")


@incidents_bp.route("/", strict_slashes=False)
def index():
    return render_template("incidents.html", active_nav="incidents", incidents=get_incidents())


@incidents_bp.route("/<incident_id>")
def detail(incident_id):
    incident = get_incident(incident_id)
    if incident is None:
        abort(404)

    elapsed = get_elapsed_seconds()
    return render_template(
        "incident_detail.html",
        active_nav="incidents",
        incident=incident,
        elapsed=elapsed,
        elapsed_label=format_elapsed(elapsed),
        reported_ago=get_reported_ago(),
    )
