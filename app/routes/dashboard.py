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
