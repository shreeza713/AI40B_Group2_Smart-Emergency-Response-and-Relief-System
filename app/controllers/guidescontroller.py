"""Emergency guide page controller (/guides)."""

from flask import render_template
from flask.views import MethodView


class GuidesView(MethodView):
    """Render emergency preparedness and first-aid guides."""

    def get(self):
        return render_template("guides.html", active_nav="guides")
