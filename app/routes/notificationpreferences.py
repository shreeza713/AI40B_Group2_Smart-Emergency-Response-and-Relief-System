"""Route paths for notification preferences (/account/notifications)."""

from app.controllers.notificationpreferencescontroller import (
    NotificationPreferencesView,
)
from app.routes.base import RouteGroup


class NotificationPreferenceRoutes(RouteGroup):
    name = "notification_preferences"
    url_prefix = "/account/notifications"
    routes = (
        (
            "/",
            NotificationPreferencesView,
            "index",
            {"strict_slashes": False, "methods": ["GET", "POST"]},
        ),
    )


notification_preferences_bp = NotificationPreferenceRoutes(__name__).blueprint
