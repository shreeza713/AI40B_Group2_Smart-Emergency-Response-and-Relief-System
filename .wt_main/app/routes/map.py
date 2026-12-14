"""Route paths for the live map (/map)."""

from app.controllers.mapcontroller import MapView, NearbyServicesView
from app.routes.base import RouteGroup


class MapRoutes(RouteGroup):
    name = "map"
    url_prefix = "/map"
    routes = (
        ("/", MapView, "index", {"strict_slashes": False}),
        ("/api/nearby", NearbyServicesView, "nearby", {"methods": ["POST"]}),
    )


map_bp = MapRoutes(__name__).blueprint
