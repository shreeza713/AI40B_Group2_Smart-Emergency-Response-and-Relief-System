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


def admin_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        user = get_current_user()
        if not user:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login"))
        if (user.get("role") or "").lower() != "admin":
            flash("Admin access is required.", "error")
            return redirect(url_for("user.profile"))
        return view_func(*args, **kwargs)

    return wrapped_view


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.find_by_id(user_id)


def render_profile_page(force_admin_layout: bool = False):
    user = get_current_user() or {}
    full_name = user.get("full_name") or ""
    role = (user.get("role") or "user").lower()
    is_admin = role == "admin"

    base_template = (
        "layouts/admin_base.html"
        if (force_admin_layout or is_admin)
        else "layouts/user_base.html"
    )

    return render_template(
        "account/profile.html",
        user=user,
        user_name=full_name,
        user_role=role,
        user_initials=User.get_initials(full_name),
        is_authenticated=bool(session.get("user_id")),
        is_admin=is_admin,
        base_template=base_template,
    )


def handle_profile_update(form_data, redirect_endpoint: str = "user.profile"):
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("auth.login"))

    full_name = (form_data.get("full_name") or "").strip()
    phone = (form_data.get("phone") or "").strip()
    department = (form_data.get("department") or "").strip()

    if not full_name:
        flash("Full name is required.", "error")
        return redirect(url_for(redirect_endpoint))

    if phone:
        valid_phone, phone_error = User.validate_phone(phone)
        if not valid_phone:
            flash(phone_error, "error")
            return redirect(url_for(redirect_endpoint))

    User.update_profile(
        user_id=user_id,
        full_name=full_name,
        phone=phone,
        department=department,
    )
    flash("Profile updated successfully.", "success")
    return redirect(url_for(redirect_endpoint))

