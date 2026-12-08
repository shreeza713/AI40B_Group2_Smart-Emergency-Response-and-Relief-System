"""Admin panel controllers (/admin)."""

from flask import render_template
from flask.views import MethodView

from app.utils.safety_data import SafetyData


class AdminView(MethodView):
    """Render the admin panel with the safety summary."""

    def get(self):
        safety_summary = SafetyData.get_admin_safety_summary()
        return render_template("admin.html", active_nav="admin", **safety_summary)
