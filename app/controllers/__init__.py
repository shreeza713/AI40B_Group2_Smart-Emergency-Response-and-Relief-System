"""Class-based controllers for ResponZa."""

from app.controllers.admincontroller import (
    AdminIncidentsFeedView,
    AdminLiveMapView,
    AdminLoginView,
    AdminLogoutView,
    AdminView,
)
from app.controllers.alertscontroller import (
    AddContactView,
    AlertsView,
    HistoryView,
    MarkSafeView,
    NotificationsView,
)
from app.controllers.authcontroller import (
    ForgotPasswordView,
    LoginView,
    LogoutView,
    RegisterView,
    ResendOtpView,
    VerifyOtpView,
)
from app.controllers.dashboardcontroller import DashboardView
from app.controllers.guidescontroller import (
    AdminGuideCreateView,
    AdminGuideEditView,
    AdminGuidesView,
    GuideDetailView,
    GuideDownloadView,
    GuideMediaView,
    GuidesListView,
)
from app.controllers.incidentscontroller import IncidentDetailView, IncidentsView
from app.controllers.mapcontroller import MapView
from app.controllers.reportcontroller import (
    AttachmentHandler,
    EmergencyConfirmationView,
    ReportView,
    RequestHelpView,
    SosSentView,
    SosView,
    StructuredEmergencyReportView,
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
    "AdminIncidentsFeedView",
    "AdminLiveMapView",
    "AdminLoginView",
    "AdminLogoutView",
    "AdminView",
    "AdminGuidesView",
    "AdminGuideCreateView",
    "AdminGuideEditView",
    "AlertsView",
    "AttachmentHandler",
    "DashboardView",
    "EmergencyConfirmationView",
    "ForgotPasswordView",
    "GuideDetailView",
    "GuideDownloadView",
    "GuideMediaView",
    "GuidesListView",
    "HistoryView",
    "IncidentDetailView",
    "IncidentsView",
    "LoginView",
    "MapView",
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
    "StructuredEmergencyReportView",
    "SubmitReportView",
    "TrackEmergencyView",
    "UpdateEmergencyView",
]
