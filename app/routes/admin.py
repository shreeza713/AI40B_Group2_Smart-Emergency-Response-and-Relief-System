

"""Admin panel routes (/admin) combining Utsha's Admin UI and Sashank's Safety Summary."""
"""Route paths for the admin panel (/admin)."""

from flask import Blueprint, render_template
from app.controllers.admincontroller import AdminView
from app.routes.base import RouteGroup

from app.utils.safety_data import get_admin_safety_summary

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
class AdminRoutes(RouteGroup):
    name = "admin"
    url_prefix = "/admin"
    routes = (
        ("/", AdminView, "index", {"strict_slashes": False}),
    )


@admin_bp.route("/", strict_slashes=False)
def index():
    safety_summary = get_admin_safety_summary()
    return render_template("admin.html", active_nav="admin", **safety_summary)
admin_bp = AdminRoutes(__name__).blueprint    