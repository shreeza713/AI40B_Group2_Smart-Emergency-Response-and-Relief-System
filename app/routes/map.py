"""Route paths for the unified Map page (/map)."""

from app.controllers.mapcontroller import (
    MapIncidentsFeedView,
    MapView,
    NearbyServicesView,
    ReportHazardView,
    ResetHazardsView,
)
from app.routes.base import RouteGroup


class MapRoutes(RouteGroup):
    name = "map"
    url_prefix = "/map"
    routes = (
        ("/", MapView, "index", {"strict_slashes": False}),
        ("/api/nearby", NearbyServicesView, "nearby", {"methods": ["POST"]}),
        (
            "/api/incidents",
            MapIncidentsFeedView,
            "incidents_feed",
            {"methods": ["GET"]},
        ),
        (
            "/navigation/report-hazard",
            ReportHazardView,
            "report_hazard",
            {"methods": ["POST"]},
        ),
        (
            "/navigation/reset-hazards",
            ResetHazardsView,
            "reset_hazards",
            {"methods": ["POST"]},
        ),
    )


map_bp = MapRoutes(__name__).blueprint
