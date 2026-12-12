"""Route paths for the admin panel (/admin)."""

from app.controllers.admincontroller import (
    AdminLoginView,
    AdminLogoutView,
    AdminView,
)
from app.routes.base import RouteGroup


class AdminRoutes(RouteGroup):
    name = "admin"
    url_prefix = "/admin"

    routes = (
        ("/login", AdminLoginView, "login"),
        ("/dashboard", AdminView, "dashboard"),
        ("/", AdminView, "index", {"strict_slashes": False}),
        ("/logout", AdminLogoutView, "logout"),
    )


admin_bp = AdminRoutes(__name__).blueprint
