
"""Route paths for incidents (/incidents)."""

from app.controllers.incidentscontroller import (
    IncidentDetailView,
    IncidentsView
)

from app.routes.base import RouteGroup


class IncidentsRoutes(RouteGroup):
    name = "incidents"
    url_prefix = "/incidents"

    routes = (
        ("/", IncidentsView, "index", {"strict_slashes": False}),
        ("/<incident_id>", IncidentDetailView, "detail", {"methods": ["GET", "POST"]}),
    )


incidents_bp = IncidentsRoutes(__name__).blueprint
