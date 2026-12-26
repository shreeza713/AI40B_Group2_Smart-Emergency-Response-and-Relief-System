"""Route paths for offline & SMS emergency reporting (/offline-report)."""

from app.controllers.offlinereportcontroller import (
    BatterySaverView,
    OfflineReportView,
    SmsReportView,
    SubmitOfflineReportView,
    SyncOfflineReportsView,
)
from app.routes.base import RouteGroup


class OfflineReportRoutes(RouteGroup):
    name = "offline_report"
    url_prefix = "/offline-report"
    routes = (
        ("/", OfflineReportView, "index", {"strict_slashes": False}),
        ("/submit", SubmitOfflineReportView, "submit"),
        ("/sms", SmsReportView, "sms"),
        ("/sync", SyncOfflineReportsView, "sync"),
        ("/battery-saver", BatterySaverView, "battery_saver"),
    )


offline_report_bp = OfflineReportRoutes(__name__).blueprint


@offline_report_bp.before_request
def _require_offline_report_feature():
    from app.utils.auth_guards import block_without_feature

    return block_without_feature("offline_report")
