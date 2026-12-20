"""Route paths for the admin panel (/admin)."""

from app.controllers.admincontroller import (
    AdminIncidentsFeedView,
    AdminLiveMapView,
    AdminLoginView,
    AdminLogoutView,
    AdminProfileView,
    AdminView,
)
from app.controllers.settingscontroller import AdminSettingsView
from app.routes.base import RouteGroup


class AdminRoutes(RouteGroup):
    name = "admin"
    url_prefix = "/admin"

    routes = (
        ("/login", AdminLoginView, "login"),
        ("/dashboard", AdminView, "dashboard"),
        ("/profile", AdminProfileView, "profile"),
        ("/settings", AdminSettingsView, "settings"),
        ("/live-map", AdminLiveMapView, "live_map"),
        ("/api/incidents", AdminIncidentsFeedView, "incidents_feed"),
        ("/", AdminView, "index", {"strict_slashes": False}),
        ("/logout", AdminLogoutView, "logout"),
    )


admin_bp = AdminRoutes(__name__).blueprint
