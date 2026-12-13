"""Route paths for alerts and safety check-ins (/alerts)."""

from app.controllers.alertscontroller import (
    AddContactView,
    AlertsView,
    DeleteAllNotificationsView,
    DeleteNotificationView,
    HistoryView,
    MarkAllNotificationsReadView,
    MarkNotificationReadView,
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
        (
            "/alerts/notifications/<int:notification_id>/read",
            MarkNotificationReadView,
            "mark_notification_read",
        ),
        (
            "/alerts/notifications/read-all",
            MarkAllNotificationsReadView,
            "mark_all_notifications_read",
        ),
        (
            "/alerts/notifications/<int:notification_id>/delete",
            DeleteNotificationView,
            "delete_notification",
        ),
        (
            "/alerts/notifications/delete-all",
            DeleteAllNotificationsView,
            "delete_all_notifications",
        ),
        ("/alerts/history", HistoryView, "history"),
    )


alerts_bp = AlertsRoutes(__name__).blueprint
