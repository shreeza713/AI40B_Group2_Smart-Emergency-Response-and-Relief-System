
"""Route paths for emergency tracking (/track-emergency, /update-emergency)."""

from app.controllers.trackingcontroller import (
    TrackEmergencyView,
    UpdateEmergencyView,
)
from app.routes.base import RouteGroup


class TrackingRoutes(RouteGroup):
    name = "tracking"
    routes = (
        ("/track-emergency/<request_id>", TrackEmergencyView, "track_emergency"),
        ("/update-emergency/<request_id>", UpdateEmergencyView, "update_emergency"),
    )


tracking_bp = TrackingRoutes(__name__).blueprint



@tracking_bp.before_request
def _require_tracking_feature():
    from app.utils.auth_guards import block_without_feature

    return block_without_feature("tracking")
