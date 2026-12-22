"""Route paths for admin-only emergency report control (/admin/reports)."""

from app.controllers.adminreportscontroller import (
    AdminReportDeleteView,
    AdminReportEditView,
    AdminReportsView,
    AdminReportSeverityView,
    AdminReportUpdateView,
)
from app.routes.base import RouteGroup


# Report management routes live under one blueprint; each view still uses admin_required.
class AdminReportsRoutes(RouteGroup):
    name = "admin_reports"
    url_prefix = "/admin/reports"

    routes = (
        ("/", AdminReportsView, "index", {"strict_slashes": False}),
        ("/<int:report_id>/update", AdminReportUpdateView, "update"),
        ("/<int:report_id>/delete", AdminReportDeleteView, "delete"),
        ("/<int:report_id>/edit", AdminReportEditView, "edit"),
        ("/<int:report_id>/severity", AdminReportSeverityView, "override_severity"),
    )


admin_reports_bp = AdminReportsRoutes(__name__).blueprint
