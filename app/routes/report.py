"""Route paths for reporting, structured emergencies, SOS, media and help requests (/report)."""

from app.controllers.reportcontroller import (
    EmergencyConfirmationView,
    MediaSentView,
    MediaView,
    ReportView,
    RequestHelpView,
    SosSentView,
    SosView,
    StructuredEmergencyReportView,
    SubmitReportView,
)
from app.routes.base import RouteGroup


class ReportRoutes(RouteGroup):
    name = "report"
    url_prefix = "/report"
    routes = (
        ("/", ReportView, "index", {"strict_slashes": False}),
        ("/submit", SubmitReportView, "submit_report"),
        ("/emergency", StructuredEmergencyReportView, "emergency"),
        ("/emergency/submit", StructuredEmergencyReportView, "submit_emergency"),
        (
            "/emergency/confirmation/<reference_id>",
            EmergencyConfirmationView,
            "emergency_confirmation",
        ),
        ("/sos", SosView, "sos"),
        ("/sos/sent/<ref>", SosSentView, "sos_sent"),
        ("/media", MediaView, "media"),
        ("/media/sent/<ref>", MediaSentView, "media_sent"),
        ("/request-help", RequestHelpView, "request_help"),
    )


report_bp = ReportRoutes(__name__).blueprint
