"""Route paths for user messages to the administrator (/messages)."""

from app.controllers.usermessagescontroller import UserMessagesView
from app.routes.base import RouteGroup


class UserMessagesRoutes(RouteGroup):
    name = "user_messages"
    url_prefix = "/messages"

    routes = (
        ("/", UserMessagesView, "index", {"strict_slashes": False}),
    )


user_messages_bp = UserMessagesRoutes(__name__).blueprint
