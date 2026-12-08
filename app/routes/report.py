"""Route paths for reporting, SOS and help requests (/report)."""

from app.controllers.reportcontroller import (
    ReportView,
    RequestHelpView,
    SosSentView,
    SosView,
    SubmitReportView,
)
from app.routes.base import RouteGroup


class ReportRoutes(RouteGroup):
    name = "report"
    url_prefix = "/report"
    routes = (
        ("/", ReportView, "index", {"strict_slashes": False}),
        ("/submit", SubmitReportView, "submit_report"),
        ("/sos", SosView, "sos"),
        ("/sos/sent/<ref>", SosSentView, "sos_sent"),
        ("/request-help", RequestHelpView, "request_help"),
    )


report_bp = ReportRoutes(__name__).blueprint
