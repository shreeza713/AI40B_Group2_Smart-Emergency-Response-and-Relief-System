<<<<<<< HEAD
"""Incidents page routes (/incidents)."""

from flask import Blueprint, render_template

incidents_bp = Blueprint("incidents", __name__, url_prefix="/incidents")


@incidents_bp.route("/", strict_slashes=False)
def index():
    return render_template("incidents.html", active_nav="incidents")
=======
"""Route paths for incidents (/incidents)."""

from app.controllers.incidentscontroller import IncidentDetailView, IncidentsView
from app.routes.base import RouteGroup


class IncidentsRoutes(RouteGroup):
    name = "incidents"
    url_prefix = "/incidents"
    routes = (
        ("/", IncidentsView, "index", {"strict_slashes": False}),
        ("/<incident_id>", IncidentDetailView, "detail"),
    )


incidents_bp = IncidentsRoutes(__name__).blueprint
>>>>>>> origin/main
