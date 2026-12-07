"""Incidents page routes (/incidents)."""

from flask import Blueprint, render_template

incidents_bp = Blueprint("incidents", __name__, url_prefix="/incidents")


@incidents_bp.route("/", strict_slashes=False)
def index():
    return render_template("incidents.html", active_nav="incidents")
