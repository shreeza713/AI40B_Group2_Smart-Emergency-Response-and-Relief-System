from functools import wraps
from flask import flash, redirect, render_template, session, url_for
from app.models.user import User


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapped_view


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.find_by_id(user_id)


def get_profile_context():
    user = get_current_user() or {}
    full_name = user.get("full_name") or ""
    return {
        "user": user,
        "user_name": full_name,
        "user_role": user.get("role") or "user",
        "user_initials": User.get_initials(full_name),
    }


def update_profile(form_data):
    user_id = session.get("user_id")
    full_name = (form_data.get("full_name") or "").strip()
    phone = (form_data.get("phone") or "").strip()
    department = (form_data.get("department") or "").strip()

    if not full_name:
        flash("Full name is required.", "error")
        return redirect(url_for("user.profile"))

    User.update_profile(
        user_id=user_id,
        full_name=full_name,
        phone=phone,
        department=department,
    )
    flash("Profile updated successfully.", "success")
    return redirect(url_for("user.profile"))


def get_settings_context():
    user = get_current_user() or {}
    return {
        "user": user,
        "theme_preference": user.get("theme_preference") or "dark",
        "email_alerts": bool(user.get("email_alerts", True)),
    }


def update_settings(form_data):
    user_id = session.get("user_id")
    theme = form_data.get("theme_preference", "dark")
    if theme not in {"light", "dark", "system"}:
        theme = "dark"

    email_alerts = bool(form_data.get("email_alerts"))
    User.update_settings(
        user_id=user_id,
        theme_preference=theme,
        email_alerts=email_alerts,
    )
    flash("Settings saved.", "success")
    return redirect(url_for("user.settings"))


def perform_logout(login_endpoint="auth.login"):
    session.pop("user_id", None)
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for(login_endpoint))
