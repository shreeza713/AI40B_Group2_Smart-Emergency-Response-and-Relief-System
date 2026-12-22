"""Route paths for live victim locations."""

from app.controllers.victimlocationcontroller import (
    ShareLocationView,
    VictimFeedView,
    VictimMapView,
)
from app.routes.base import RouteGroup


class VictimLocationRoutes(RouteGroup):
    name = "victim_location"
    routes = (
        (
            "/api/my-location/<reference_id>",
            ShareLocationView,
            "share",
            {"methods": ["POST", "DELETE"]},
        ),
        (
            "/admin/victim-locations",
            VictimMapView,
            "map",
        ),
        (
            "/admin/api/victim-locations",
            VictimFeedView,
            "feed",
        ),
    )


victim_location_bp = VictimLocationRoutes(__name__).blueprint
