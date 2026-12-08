"""Route paths for alerts and safety check-ins (/alerts)."""

from app.controllers.alertscontroller import (
    AddContactView,
    AlertsView,
    HistoryView,
    MarkSafeView,
    NotificationsView,
)
from app.routes.base import RouteGroup


class AlertsRoutes(RouteGroup):
    name = "alerts"
    routes = (
        ("/alerts", AlertsView, "index"),
        ("/alerts/mark-safe", MarkSafeView, "mark_safe"),
        ("/alerts/add-contact", AddContactView, "add_contact"),
        ("/alerts/notifications", NotificationsView, "notifications"),
        ("/alerts/history", HistoryView, "history"),
    )


alerts_bp = AlertsRoutes(__name__).blueprint
