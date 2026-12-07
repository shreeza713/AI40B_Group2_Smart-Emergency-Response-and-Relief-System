"""Live Map page controllers (/map)."""

from flask import render_template
from flask.views import MethodView


class MapView(MethodView):
    """Render the live map page."""

    def get(self):
        return render_template("map.html", active_nav="map")
