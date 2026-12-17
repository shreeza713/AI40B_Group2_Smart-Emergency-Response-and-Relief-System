
"""Route paths for the dashboard."""

from app.controllers.dashboardcontroller import DashboardView
from app.routes.base import RouteGroup


class DashboardRoutes(RouteGroup):
    name = "dashboard"
    routes = (
        ("/dashboard", DashboardView, "index"),
    )


dashboard_bp = DashboardRoutes(__name__).blueprint
