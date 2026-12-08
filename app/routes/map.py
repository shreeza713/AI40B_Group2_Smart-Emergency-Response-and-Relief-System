<<<<<<< HEAD
"""Live Map page routes (/map)."""

from flask import Blueprint, render_template

map_bp = Blueprint("map", __name__, url_prefix="/map")


@map_bp.route("/", strict_slashes=False)
def index():
    return render_template("map.html", active_nav="map")
=======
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
>>>>>>> origin/main
