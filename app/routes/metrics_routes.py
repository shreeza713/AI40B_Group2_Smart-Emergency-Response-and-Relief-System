"""Route paths for the admin response-time metrics dashboard."""

from app.controllers.metricscontrollers import (
    MetricsExportView,
    MetricsSummaryView,
    MetricsView,
)
from app.routes.base import RouteGroup


class MetricsRoutes(RouteGroup):
    name = "metrics"
    url_prefix = "/admin/metrics"

    routes = (
        ("/", MetricsView, "index", {"strict_slashes": False}),
        ("/api/summary", MetricsSummaryView, "summary"),
        ("/api/data", MetricsSummaryView, "data"),
        ("/export", MetricsExportView, "export"),
    )

    def __init__(self, import_name=None):
        super().__init__(import_name or __name__)


metrics_bp = MetricsRoutes().blueprint
