"""Authentication controllers for regular users (/login, /register, /verify-otp, /logout)."""

from datetime import datetime

import pymysql
from flask import (
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask.views import MethodView

from app.models.role import RoleModel
from app.models.user import User
from app.utils.otp_service import generate_otp_code, send_otp
from app.utils.translations import (
    LANGUAGE_COOKIE_NAME,
    SUPPORTED_LANGUAGES,
    clear_session_preserving_language,
)


def _issue_verification_otp(user_id: int, phone: str | None, email: str | None) -> None:
    """Create, store, and dispatch an account verification OTP."""
    otp_code = generate_otp_code()
    User.set_otp(user_id, otp_code, purpose="verify", expires_minutes=10)
    delivery = send_otp(phone, email, otp_code)

    session["pending_verify_user_id"] = user_id
    session["pending_verify_identity"] = email or phone or ""
    # Never show a code on screen outside automated tests.
    if current_app.testing and delivery.get("dev_otp"):
        session["pending_dev_otp"] = delivery["dev_otp"]
    else:
        session.pop("pending_dev_otp", None)


class LoginView(MethodView):
    """Render the User Login page and handle regular user sign-in."""

    def get(self):
        if session.get("user_id") and session.get("auth_portal") == "user":
            if session.get("user_role") == "user":
                return redirect(url_for("dashboard.index"))
        if session.get("user_id") and session.get("auth_portal") == "admin":
            if session.get("user_role") == "admin":
                return redirect(url_for("admin.dashboard"))
        return render_template("login.html")

    def post(self):
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")

        if not identity or not password:
            flash("Please enter your email/phone and password.", "error")
            return render_template("login.html")

        try:
            user = User.find_by_identity(identity)

            if not user:
                flash("Invalid email/phone or password.", "error")
                return render_template("login.html")

            locked_until = user.get("locked_until")
            if locked_until and locked_until > datetime.now():
                flash(
                    "Your account is temporarily locked. Please try again later.",
                    "error",
                )
                return render_template("login.html")

            if not User.verify_password(password, user.get("password_hash")):
                User.record_failed_login(user["id"])
                flash("Invalid email/phone or password.", "error")
                return render_template("login.html")

            # Enforce strict separation: admins must use /admin/login.
            if user.get("role") != "user":
                flash(
                    "Administrators must sign in through the Admin Login portal.",
                    "error",
                )
                return render_template("login.html")

            # Require OTP verification before allowing first login.
            if not user.get("is_verified"):
                # Send the OTP to the email address entered during login when
                # one is provided, so it reaches the inbox the user expects.
                login_email = (
                    User.normalize_email(identity)
                    if "@" in identity
                    else user.get("email")
                )
                _issue_verification_otp(
                    user["id"], user.get("phone"), login_email
                )
                flash(
                    "Please verify your account using the OTP before logging in.",
                    "error",
                )
                return redirect(url_for("auth.verify_otp"))

            User.reset_failed_logins(user["id"])

            preserved_lang = clear_session_preserving_language(
                session, request.cookies.get(LANGUAGE_COOKIE_NAME)
            )
            db_lang = user.get("preferred_language")
            if preserved_lang in SUPPORTED_LANGUAGES:
                session["lang"] = preserved_lang
                if db_lang != preserved_lang:
                    User.update_preferred_language(user["id"], preserved_lang)
            elif db_lang in SUPPORTED_LANGUAGES:
                session["lang"] = db_lang

            session["user_id"] = user["id"]
            session["user_role"] = "user"
            session["user_name"] = user["full_name"]
            session["user_email"] = user.get("email")
            session["auth_portal"] = "user"

            flash("Welcome back!", "success")
            return redirect(url_for("dashboard.index"))

        except Exception:
            current_app.logger.exception("User login failed")
            flash(
                "Something went wrong while logging in. Please try again.",
                "error",
            )
            return render_template("login.html")


class RegisterView(MethodView):
    """Render the User Registration page and save new user accounts in MySQL."""

    def get(self):
        if session.get("user_id") and session.get("auth_portal") == "user":
            return redirect(url_for("dashboard.index"))
        return render_template("register.html", form_data={})

    def post(self):
        fullname = request.form.get("fullname", "").strip()
        email = User.normalize_email(request.form.get("email", ""))
        phone = User.normalize_phone(request.form.get("phone", ""))
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        form_data = {
            "fullname": fullname,
            "email": email,
            "phone": request.form.get("phone", "").strip(),
        }

        if len(fullname) < 2:
            flash("Please enter your full name.", "error")
            return render_template("register.html", form_data=form_data)

        email_ok, email_err = User.validate_email(email)
        if not email_ok:
            flash(email_err, "error")
            return render_template("register.html", form_data=form_data)

        phone_ok, phone_err = User.validate_phone(phone)
        if not phone_ok:
            flash(phone_err, "error")
            return render_template("register.html", form_data=form_data)

        admin_email = (current_app.config.get("ADMIN_EMAIL") or "").strip().lower()
        if email == admin_email:
            flash("This email address cannot be used for user registration.", "error")
            return render_template("register.html", form_data=form_data)

        valid_pw, pw_msg = User.validate_password(password)
        if not valid_pw:
            flash(pw_msg, "error")
            return render_template("register.html", form_data=form_data)

        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("register.html", form_data=form_data)

        try:
            if User.find_by_email(email):
                flash("An account with this email address already exists.", "error")
                return render_template("register.html", form_data=form_data)

            if User.find_by_phone(phone):
                flash("An account with this phone number already exists.", "error")
                return render_template("register.html", form_data=form_data)

            user_id = User.create(
                full_name=fullname,
                email=email,
                phone=phone,
                password=password,
                role="user",
                is_verified=0,
            )

            if not user_id:
                flash("Unable to save your account. Please try again.", "error")
                return render_template("register.html", form_data=form_data)

            # Every new account starts in the victim role (US 1.5).
            try:
                RoleModel.set_user_roles(user_id, [RoleModel.DEFAULT_ROLE_KEY])
            except Exception:
                current_app.logger.warning(
                    "Could not save the default role for new user %s", user_id
                )

            _issue_verification_otp(user_id, phone, email)

            flash(
                "Account saved! Please verify your account with the 6-digit OTP before signing in.",
                "success",
            )
            return redirect(url_for("auth.verify_otp"))

        except pymysql.err.IntegrityError:
            flash("An account with this email or phone number already exists.", "error")
            return render_template("register.html", form_data=form_data)

        except Exception:
            current_app.logger.exception("User registration failed")
            flash(
                "Unable to create your account. Please check your database connection.",
                "error",
            )
            return render_template("register.html", form_data=form_data)


class VerifyOtpView(MethodView):
    """Verify the registration OTP before activating a user account."""

    def get(self):
        return render_template(
            "verify_otp.html",
            identity=session.get("pending_verify_identity", ""),
            dev_otp=session.get("pending_dev_otp"),
        )

    def post(self):
        identity = request.form.get("identity", "").strip()
        otp_code = request.form.get("otp", "").strip()
        user_id = session.get("pending_verify_user_id")

        try:
            user = User.find_by_id(user_id) if user_id else None
            if not user and identity:
                user = User.find_by_identity(identity)

            if not user or user.get("role") != "user":
                flash("No matching unverified user account was found.", "error")
                return render_template(
                    "verify_otp.html",
                    identity=identity,
                    dev_otp=session.get("pending_dev_otp"),
                )

            ok, message = User.verify_otp(user["id"], otp_code, purpose="verify")
            if ok:
                session.pop("pending_verify_user_id", None)
                session.pop("pending_verify_identity", None)
                session.pop("pending_dev_otp", None)
                flash(
                    "Account verified and activated! You can now sign in.",
                    "success",
                )
                return redirect(url_for("auth.login"))

            flash(message, "error")
            return render_template(
                "verify_otp.html",
                identity=identity or user.get("email") or user.get("phone") or "",
                dev_otp=session.get("pending_dev_otp"),
            )

        except Exception:
            current_app.logger.exception("OTP verification failed")
            flash("Unable to verify OTP right now. Please try again.", "error")
            return render_template(
                "verify_otp.html",
                identity=identity,
                dev_otp=session.get("pending_dev_otp"),
            )


class ResendOtpView(MethodView):
    """Generate and send a fresh OTP for an unverified user account."""

    def post(self):
        identity = request.form.get("identity", "").strip()
        user_id = session.get("pending_verify_user_id")

        try:
            user = User.find_by_id(user_id) if user_id else None
            if not user and identity:
                user = User.find_by_identity(identity)

            if not user or user.get("role") != "user":
                flash("No matching user account found.", "error")
                return redirect(url_for("auth.verify_otp"))

            if user.get("is_verified"):
                session.pop("pending_verify_user_id", None)
                session.pop("pending_verify_identity", None)
                session.pop("pending_dev_otp", None)
                flash("Your account is already verified. Please sign in.", "success")
                return redirect(url_for("auth.login"))

            # Send the OTP to the email address entered when one is provided.
            resend_email = (
                User.normalize_email(identity)
                if "@" in identity
                else user.get("email")
            )
            _issue_verification_otp(user["id"], user.get("phone"), resend_email)
            flash("A new 6-digit OTP has been issued.", "success")
            return redirect(url_for("auth.verify_otp"))

        except Exception:
            current_app.logger.exception("Resend OTP failed")
            flash("Unable to resend OTP right now. Please try again.", "error")
            return redirect(url_for("auth.verify_otp"))


class LogoutView(MethodView):
    """Log out the current user session."""

    def get(self):
        # Typing /logout in the URL bar must not log the user out.
        # Logout is only performed via the manual Sign Out button (POST).
        return redirect(url_for("auth.login"))

    def post(self):
        clear_session_preserving_language(
            session, request.cookies.get(LANGUAGE_COOKIE_NAME)
        )
        flash("You have been logged out.", "success")
        return redirect(url_for("auth.login"))


class ForgotPasswordView(MethodView):
    """Send a password reset code by email."""

    def get(self):
        return render_template("forgot_password.html")

    def post(self):
        identity = request.form.get("identity", "").strip()

        if not identity:
            flash("Please enter your email or phone number.", "error")
            return render_template("forgot_password.html")

        try:
            user = User.find_by_identity(identity)
            # Send the reset code to the email address entered when one is provided.
            reset_email = (
                User.normalize_email(identity)
                if "@" in identity
                else (user.get("email") if user else None)
            )
            if user and reset_email:
                otp_code = generate_otp_code()
                User.set_otp(
                    user["id"], otp_code, purpose="reset", expires_minutes=15
                )
                delivery = send_otp(
                    user.get("phone"),
                    reset_email,
                    otp_code,
                    purpose="reset",
                    minutes=15,
                )

                if delivery.get("channel") == "email":
                    session["pending_reset_user_id"] = user["id"]
                    session["pending_reset_identity"] = reset_email
                    session.pop("pending_dev_otp", None)
                    flash(
                        "We sent a 6-digit reset code to your email address.",
                        "success",
                    )
                    return redirect(url_for("auth.reset_password"))

                # Local fallback is for automated tests only.
                if current_app.testing:
                    session["pending_reset_user_id"] = user["id"]
                    session["pending_reset_identity"] = reset_email
                    session["pending_dev_otp"] = delivery.get("dev_otp")
                    flash(
                        "Email was not sent. Use the local reset code shown on the next page.",
                        "info",
                    )
                    return redirect(url_for("auth.reset_password"))

                current_app.logger.error(
                    "Password reset email to %s failed: %s",
                    user.get("email"),
                    delivery.get("error"),
                )
                flash(
                    "We could not send the reset email right now. Please try again later.",
                    "error",
                )
                return render_template("forgot_password.html")
        except Exception:
            current_app.logger.exception("Forgot password request failed")
            flash(
                "Unable to process the password reset right now. Please try again later.",
                "error",
            )
            return render_template("forgot_password.html")

        flash(
            "No account was found with that email or phone number. Check the spelling and try again.",
            "error",
        )
        return render_template("forgot_password.html")


class ResetPasswordView(MethodView):
    """Check the emailed reset code and save a new password."""

    def get(self):
        if not session.get("pending_reset_user_id"):
            flash("Please request a password reset code first.", "info")
            return redirect(url_for("auth.forgot_password"))
        return render_template(
            "reset_password.html",
            identity=session.get("pending_reset_identity", ""),
            dev_otp=session.get("pending_dev_otp"),
        )

    def post(self):
        identity = request.form.get("identity", "").strip()
        otp_code = request.form.get("otp", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        user_id = session.get("pending_reset_user_id")

        def show_page(message=None, category="error"):
            if message:
                flash(message, category)
            return render_template(
                "reset_password.html",
                identity=identity or session.get("pending_reset_identity", ""),
                dev_otp=session.get("pending_dev_otp"),
            )

        if not otp_code:
            return show_page("Please enter the 6-digit reset code.")

        valid_pw, pw_msg = User.validate_password(password)
        if not valid_pw:
            return show_page(pw_msg)

        if password != confirm:
            return show_page("Passwords do not match.")

        try:
            user = User.find_by_id(user_id) if user_id else None
            if not user and identity:
                user = User.find_by_identity(identity)

            if not user:
                return show_page("No matching user account was found.")

            ok, message = User.verify_otp(user["id"], otp_code, purpose="reset")
            if not ok:
                return show_page(message)

            User.update_password(user["id"], password)
            session.pop("pending_reset_user_id", None)
            session.pop("pending_reset_identity", None)
            session.pop("pending_dev_otp", None)

            flash("Your password has been reset. You can now sign in.", "success")
            return redirect(url_for("auth.login"))

        except Exception:
            current_app.logger.exception("Password reset failed")
            return show_page("Unable to reset the password right now. Please try again.")
