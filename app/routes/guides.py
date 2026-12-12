"""Route paths for Preparedness Guides & Training (/guides)."""

from app.controllers.guidescontroller import (
    AdminGuideCreateView,
    AdminGuideEditView,
    AdminGuidesView,
    GuideDetailView,
    GuideDownloadView,
    GuideMediaView,
    GuidesListView,
)
from app.routes.base import RouteGroup


class GuidesRoutes(RouteGroup):
    name = "guides"
    url_prefix = "/guides"
    routes = (
        ("/", GuidesListView, "index", {"strict_slashes": False}),
        ("/<int:guide_id>", GuideDetailView, "detail"),
        ("/<int:guide_id>/media", GuideMediaView, "media"),
        ("/<int:guide_id>/download", GuideDownloadView, "download"),
        ("/admin", AdminGuidesView, "admin_manage"),
        ("/admin/add", AdminGuideCreateView, "admin_add"),
        ("/admin/<int:guide_id>/edit", AdminGuideEditView, "admin_edit"),
    )


guides_bp = GuidesRoutes(__name__).blueprint
