"""Route paths for community hazard reports (/hazards)."""

from app.controllers.hazardcontroller import (
    AdminHazardActionView,
    AdminHazardListView,
    HazardConfirmView,
    HazardCreateView,
    HazardListView,
)
from app.routes.base import RouteGroup


class HazardRoutes(RouteGroup):
    name = "hazards"
    url_prefix = "/hazards"
    routes = (
        ("/", HazardListView, "index", {"strict_slashes": False}),
        ("/report", HazardCreateView, "report", {"methods": ["POST"]}),
        (
            "/<int:hazard_id>/confirm",
            HazardConfirmView,
            "confirm",
            {"methods": ["POST"]},
        ),
        ("/admin", AdminHazardListView, "admin"),
        (
            "/admin/<int:hazard_id>/<action>",
            AdminHazardActionView,
            "admin_action",
            {"methods": ["POST"]},
        ),
    )


hazards_bp = HazardRoutes(__name__).blueprint


@hazards_bp.before_request
def _require_hazard_feature():
    """User hazard pages need the report feature; admin pages use admin access."""
    from flask import request

    from app.utils.auth_guards import block_without_feature

    if request.endpoint in ("hazards.admin", "hazards.admin_action"):
        return None
    return block_without_feature("emergency_report")
