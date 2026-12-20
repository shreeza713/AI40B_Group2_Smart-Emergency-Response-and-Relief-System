"""Route paths for admin-only user management (/admin/users)."""

from app.controllers.adminuserscontroller import AdminUserActionView, AdminUsersView
from app.routes.base import RouteGroup


class AdminUsersRoutes(RouteGroup):
    name = "admin_users"
    url_prefix = "/admin/users"

    routes = (
        ("/", AdminUsersView, "index", {"strict_slashes": False}),
        ("/<int:user_id>/<action>", AdminUserActionView, "action"),
    )


admin_users_bp = AdminUsersRoutes(__name__).blueprint
