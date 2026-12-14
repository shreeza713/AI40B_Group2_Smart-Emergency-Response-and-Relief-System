"""Route paths for security & data privacy (/security)."""

from app.controllers.securitycontroller import (
    RequestDeletionView,
    SaveConsentView,
    SecurityView,
)
from app.routes.base import RouteGroup


class SecurityRoutes(RouteGroup):
    name = "security"
    url_prefix = "/security"
    routes = (
        ("/", SecurityView, "index", {"strict_slashes": False}),
        ("/consent", SaveConsentView, "save_consent"),
        ("/deletion", RequestDeletionView, "request_deletion"),
    )


security_bp = SecurityRoutes(__name__).blueprint
