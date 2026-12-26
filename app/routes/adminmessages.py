"""Route paths for admin user-message inbox (/admin/messages)."""

from app.controllers.adminmessagescontroller import AdminMessagesView
from app.routes.base import RouteGroup


class AdminMessagesRoutes(RouteGroup):
    name = "admin_messages"
    url_prefix = "/admin/messages"

    routes = (
        ("/", AdminMessagesView, "index", {"strict_slashes": False}),
    )


admin_messages_bp = AdminMessagesRoutes(__name__).blueprint
