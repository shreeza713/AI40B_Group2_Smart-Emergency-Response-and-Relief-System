"""Route paths for emergency guides (/guides)."""

from app.controllers.guidescontroller import GuidesView
from app.routes.base import RouteGroup


class GuidesRoutes(RouteGroup):
    name = "guides"
    url_prefix = "/guides"
    routes = (
        ("/", GuidesView, "index", {"strict_slashes": False}),
    )


guides_bp = GuidesRoutes(__name__).blueprint