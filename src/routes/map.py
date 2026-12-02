"""Live Map page routes (/map)."""

from flask import Blueprint, render_template

map_bp = Blueprint("map", __name__, url_prefix="/map")


@map_bp.route("/", strict_slashes=False)
def index():
    return render_template("map.html", active_nav="map")
