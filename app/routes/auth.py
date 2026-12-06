"""Route paths for authentication (/login and /register)."""

from app.controllers.authcontroller import LoginView, RegisterView
from app.routes.base import RouteGroup


class AuthRoutes(RouteGroup):
    name = "auth"
    routes = (
        ("/login", LoginView, "login"),
        ("/register", RegisterView, "register"),
    )


auth_bp = AuthRoutes(__name__).blueprint
