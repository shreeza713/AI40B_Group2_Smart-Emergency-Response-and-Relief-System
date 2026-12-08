"""Route paths for the live map (/map)."""

from app.controllers.mapcontroller import MapView
from app.routes.base import RouteGroup


class MapRoutes(RouteGroup):
    name = "map"
    url_prefix = "/map"
    routes = (
        ("/", MapView, "index", {"strict_slashes": False}),
    )


map_bp = MapRoutes(__name__).blueprint
