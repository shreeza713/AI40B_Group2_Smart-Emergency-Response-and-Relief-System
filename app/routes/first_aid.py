"""Route paths for Step-by-Step First-Aid Guidance (/first-aid)."""

from app.controllers.firstaidcontroller import FirstAidDetailView, FirstAidListView
from app.routes.base import RouteGroup


class FirstAidRoutes(RouteGroup):
    name = "first_aid"
    url_prefix = "/first-aid"
    routes = (
        ("/", FirstAidListView, "index", {"strict_slashes": False}),
        ("/<slug>", FirstAidDetailView, "detail"),
    )


first_aid_bp = FirstAidRoutes(__name__).blueprint
