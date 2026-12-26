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


# Which role feature each report page needs (US 1.5 role access).
_FEATURE_BY_ENDPOINT = {
    "report.index": "emergency_report",
    "report.submit_report": "emergency_report",
    "report.emergency": "emergency_report",
    "report.submit_emergency": "emergency_report",
    "report.emergency_confirmation": "emergency_report",
    "report.media": "emergency_report",
    "report.media_sent": "emergency_report",
    "report.sos": "sos",
    "report.sos_sent": "sos",
    "report.request_help": "sos",
}


@report_bp.before_request
def _require_report_feature():
    from flask import request

    from app.utils.auth_guards import block_without_feature

    feature = _FEATURE_BY_ENDPOINT.get(request.endpoint)
    if not feature:
        return None
    return block_without_feature(feature)
