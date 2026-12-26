
"""Route paths for incidents (/incidents)."""

from app.controllers.incidentscontroller import (
    ChatController,
    IncidentDetailView,
    IncidentsView
)

from app.routes.base import RouteGroup


class IncidentsRoutes(RouteGroup):
    name = "incidents"
    url_prefix = "/incidents"

    routes = (
        ("/", IncidentsView, "index", {"strict_slashes": False}),
        ("/<incident_id>", IncidentDetailView, "detail", {"methods": ["GET", "POST"]}),
    )


incidents_bp = IncidentsRoutes(__name__).blueprint

incidents_bp.add_url_rule(
    "/<incident_id>/chat",
    "chat_thread",
    view_func=ChatController.get_thread,
    methods=["GET"],
)
incidents_bp.add_url_rule(
    "/<incident_id>/chat/send",
    "chat_send",
    view_func=ChatController.send_message,
    methods=["POST"],
)
incidents_bp.add_url_rule(
    "/<incident_id>/chat/typing",
    "chat_typing",
    view_func=ChatController.set_typing,
    methods=["POST"],
)


@incidents_bp.before_request
def _require_incident_chat_feature():
    from app.utils.auth_guards import block_without_feature

    return block_without_feature("incident_chat")
