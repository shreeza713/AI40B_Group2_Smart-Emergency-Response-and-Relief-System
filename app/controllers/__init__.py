"""Class-based controllers for ResponZa."""

from app.controllers.admincontroller import AdminView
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
from app.controllers.authcontroller import LoginView, RegisterView
from app.controllers.dashboardcontroller import DashboardView
from app.controllers.incidentscontroller import IncidentDetailView, IncidentsView
from app.controllers.mapcontroller import MapView
from app.controllers.reportcontroller import (
    AttachmentHandler,
    ReportView,
    RequestHelpView,
    SosSentView,
    SosView,
    SubmitReportView,
)
from app.controllers.securitycontroller import (
    RequestDeletionView,
    SaveConsentView,
    SecurityView,
)
from app.controllers.trackingcontroller import (
    TrackEmergencyView,
    UpdateEmergencyView,
)

__all__ = [
    "AddContactView",
    "AdminView",
    "AlertsView",
    "AttachmentHandler",
    "DashboardView",
    "DeleteAllNotificationsView",
    "DeleteNotificationView",
    "HistoryView",
    "IncidentDetailView",
    "IncidentsView",
    "LoginView",
    "MapView",
    "MarkAllNotificationsReadView",
    "MarkNotificationReadView",
    "MarkSafeView",
    "NotificationsView",
    "RegisterView",
    "ReportView",
    "RequestDeletionView",
    "RequestHelpView",
    "SaveConsentView",
    "SecurityView",
    "SosSentView",
    "SosView",
    "SubmitReportView",
    "TrackEmergencyView",
    "UpdateEmergencyView",
]
