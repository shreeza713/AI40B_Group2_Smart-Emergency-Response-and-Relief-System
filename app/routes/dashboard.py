<<<<<<< HEAD
"""Dashboard page routes (/ and /dashboard)."""

from flask import Blueprint, render_template

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
def index():
    return render_template("dashboard.html", active_nav="dashboard")
=======
"""Route paths for the dashboard (/ and /dashboard)."""

from app.controllers.dashboardcontroller import DashboardView
from app.routes.base import RouteGroup


class DashboardRoutes(RouteGroup):
    name = "dashboard"
    routes = (
        ("/", DashboardView, "index"),
        ("/dashboard", DashboardView, "index"),
    )


dashboard_bp = DashboardRoutes(__name__).blueprint
>>>>>>> origin/main
