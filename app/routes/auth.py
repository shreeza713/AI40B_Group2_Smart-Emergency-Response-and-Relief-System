"""Route paths for authentication (/login, /register, /verify-otp, /logout)."""

from app.controllers.authcontroller import (
    ForgotPasswordView,
    LoginView,
    LogoutView,
    RegisterView,
    ResendOtpView,
    ResetPasswordView,
    VerifyOtpView,
)
from app.routes.base import RouteGroup


class AuthRoutes(RouteGroup):
    name = "auth"
    routes = (
        ("/login", LoginView, "login"),
        ("/register", RegisterView, "register"),
        ("/verify-otp", VerifyOtpView, "verify_otp"),
        ("/resend-otp", ResendOtpView, "resend_otp"),
        ("/logout", LogoutView, "logout"),
        ("/forgot-password", ForgotPasswordView, "forgot_password"),
        ("/reset-password", ResetPasswordView, "reset_password"),
    )


auth_bp = AuthRoutes(__name__).blueprint
