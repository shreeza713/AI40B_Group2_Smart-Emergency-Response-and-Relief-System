"""Live Map page controllers (/map)."""

from flask import render_template
from flask.views import MethodView

from app.utils.auth_guards import login_required


class MapView(MethodView):
    """Render the live map page."""

    decorators = [login_required]

    def get(self):
        return render_template("map.html", active_nav="map")
