"""Route paths for the admin panel (/admin)."""

from app.controllers.admincontroller import AdminView
from app.routes.base import RouteGroup


class AdminRoutes(RouteGroup):
    name = "admin"
    url_prefix = "/admin"
    routes = (
        ("/", AdminView, "index", {"strict_slashes": False}),
    )


admin_bp = AdminRoutes(__name__).blueprint
