"""Route paths for admin responder recommendations (/admin/responders)."""

from app.controllers.adminresponderscontroller import (
    AdminResponderAssignView,
    AdminResponderRespondView,
    AdminRespondersView,
)
from app.routes.base import RouteGroup


class AdminRespondersRoutes(RouteGroup):
    name = "admin_responders"
    url_prefix = "/admin/responders"

    routes = (
        ("/", AdminRespondersView, "index", {"strict_slashes": False}),
        ("/assign", AdminResponderAssignView, "assign"),
        ("/respond/<int:assignment_id>", AdminResponderRespondView, "respond"),
    )


admin_responders_bp = AdminRespondersRoutes(__name__).blueprint
