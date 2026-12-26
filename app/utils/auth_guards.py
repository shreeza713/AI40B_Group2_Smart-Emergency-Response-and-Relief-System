"""Session verification and role-based access control decorators."""

from functools import wraps

from flask import current_app, flash, jsonify, redirect, request, session, url_for

from app.models.role import RoleModel
from app.models.user import User
from app.utils.translations import LANGUAGE_COOKIE_NAME, clear_session_preserving_language


def _load_verified_session_user():
    """Validate the session against MySQL and return (user, portal) or (None, None)."""
    user_id = session.get("user_id")
    session_role = session.get("user_role")
    auth_portal = session.get("auth_portal")

    if not user_id or not session_role or auth_portal not in ("user", "admin"):
        return None, None

    user = User.find_by_id(user_id)
    if not user or not user.get("is_verified"):
        clear_session_preserving_language(session, request.cookies.get(LANGUAGE_COOKIE_NAME))
        return None, None

    db_role = user.get("role")
    # Clear stale sessions when the role or portal no longer matches the database.
    if db_role != session_role or auth_portal != db_role:
        clear_session_preserving_language(session, request.cookies.get(LANGUAGE_COOKIE_NAME))
        return None, None

    if db_role == "admin":
        admin_email = (current_app.config.get("ADMIN_EMAIL") or "").strip().lower()
        if (user.get("email") or "").strip().lower() != admin_email:
            clear_session_preserving_language(session, request.cookies.get(LANGUAGE_COOKIE_NAME))
            return None, None

    # Keep session display fields synchronized with the database record.
    session["user_name"] = user["full_name"]
    session["user_role"] = db_role
    session["user_email"] = user.get("email")
    return user, db_role


def login_required(view_func):
    """Require any verified, authenticated account (user or admin)."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user, _ = _load_verified_session_user()
        if not user:
            flash("Please sign in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapped


def user_required(view_func):
    """Require an authenticated regular user; never treat an admin as a regular user."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user, role = _load_verified_session_user()
        if not user:
            flash("Please sign in to access your dashboard.", "error")
            return redirect(url_for("auth.login"))

        if role == "admin":
            flash("Administrators must use the Admin Dashboard.", "error")
            return redirect(url_for("admin.dashboard"))

        if role != "user":
            clear_session_preserving_language(session, request.cookies.get(LANGUAGE_COOKIE_NAME))
            flash("You are not authorized to access this dashboard.", "error")
            return redirect(url_for("auth.login"))

        return view_func(*args, **kwargs)

    return wrapped


def api_user_required(view_func):
    """Require a verified regular user and return JSON authentication errors."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user, role = _load_verified_session_user()
        if not user:
            return jsonify({"error": "Authentication required."}), 401

        if role != "user":
            return jsonify({"error": "Regular user access required."}), 403

        return view_func(*args, **kwargs)

    return wrapped


def block_without_feature(feature_key):
    """Redirect a signed-in user who does not have the role for a feature.

    Returns None when the request may continue. Anonymous visitors are left to
    the view decorators, so they still go to the login page.
    """
    user_id = session.get("user_id")
    role = (session.get("user_role") or "user").lower()
    if not user_id:
        return None
    # A stale session is handled by the view's own sign-in guard.
    if not User.find_by_id(user_id):
        return None
    if role == "admin":
        return None

    role_keys = RoleModel.get_user_roles(user_id, role)
    if RoleModel.can_access(role, role_keys, feature_key):
        return None

    flash(
        "Your selected roles do not include this feature. Add the role in Settings first.",
        "error",
    )
    return redirect(url_for("dashboard.index"))


def _feature_access_denied(feature_key):
    """Return (user, role, role_keys, allowed) for a feature check."""
    user, role = _load_verified_session_user()
    if not user:
        return None, None, [], False
    if (role or "").lower() == "admin":
        return user, role, list(RoleModel.get_user_roles(user.get("id"), role)), True

    role_keys = RoleModel.get_user_roles(user.get("id"), role)
    allowed = RoleModel.can_access(role, role_keys, feature_key)
    return user, role, role_keys, allowed


def role_feature_required(feature_key):
    """Require a regular user role feature. Admins always have access."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            # Anonymous visitors are sent to login by the view's own guard.
            if session.get("user_id"):
                blocked = block_without_feature(feature_key)
                if blocked is not None:
                    return blocked
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


def admin_required(view_func):
    """Require the authenticated predefined administrator account."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user, role = _load_verified_session_user()
        # Admin API calls return JSON errors instead of redirects.
        is_api = request.path.startswith("/admin/api/")

        if not user:
            if is_api:
                return jsonify({"error": "Admin authentication required."}), 401
            flash("Please sign in through the Admin Login portal.", "error")
            return redirect(url_for("admin.login"))

        if role != "admin":
            if is_api:
                return jsonify({"error": "Administrator access required."}), 403
            flash("You are not authorized to access the admin dashboard.", "error")
            return redirect(url_for("dashboard.index"))

        return view_func(*args, **kwargs)

    return wrapped
