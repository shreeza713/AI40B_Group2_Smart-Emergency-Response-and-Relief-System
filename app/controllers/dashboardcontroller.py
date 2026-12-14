"""Dashboard page controller (/dashboard)."""

from flask import render_template
from flask.views import MethodView

from app.utils.auth_guards import user_required


class DashboardView(MethodView):
    """Render the User Dashboard only for authenticated regular users."""

    decorators = [user_required]

    def get(self):
        return render_template(
            "dashboard.html",
            active_nav="dashboard",
        )
