"""Route paths for admin-only site announcements (/admin/announcements)."""

from app.controllers.adminannouncementscontroller import (
    AdminAnnouncementActionView,
    AdminAnnouncementsView,
)
from app.routes.base import RouteGroup


class AdminAnnouncementsRoutes(RouteGroup):
    name = "admin_announcements"
    url_prefix = "/admin/announcements"

    routes = (
        ("/", AdminAnnouncementsView, "index", {"strict_slashes": False}),
        ("/<int:announcement_id>/<action>", AdminAnnouncementActionView, "action"),
    )


admin_announcements_bp = AdminAnnouncementsRoutes(__name__).blueprint
