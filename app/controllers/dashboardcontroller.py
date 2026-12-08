"""Dashboard page controllers (/ and /dashboard)."""

from flask import render_template
from flask.views import MethodView


class DashboardView(MethodView):
    """Render the main dashboard."""

    def get(self):
        return render_template("dashboard.html", active_nav="dashboard")
