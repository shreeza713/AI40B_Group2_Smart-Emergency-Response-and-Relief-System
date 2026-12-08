"""Route paths for authentication."""

from app.controllers.authcontroller import (
    ForgotPasswordView,
    LoginView,
    RegisterView,
)
from app.routes.base import RouteGroup


class AuthRoutes(RouteGroup):
    name = "auth"
    routes = (
        ("/login", LoginView, "login"),
        ("/register", RegisterView, "register"),
        ("/forgot-password", ForgotPasswordView, "forgot_password"),
    )


auth_bp = AuthRoutes(__name__).blueprint
