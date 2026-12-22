
"""
Main Flask application setup for ResponZa.
"""

import os

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect

from config import Config
from app.routes import ALL_BLUEPRINTS
from app.utils.emergency_icons import (
    get_emergency_icon,
    get_icon_instructions,
    get_icon_instructions_ui,
)
from app.utils.i18n import get_language, t, translate

csrf = CSRFProtect()


def _get_initials(full_name: str) -> str:
    parts = [p[0].upper() for p in full_name.split() if p]
    return "".join(parts[:2]) or "MR"


def create_app(testing: bool = False) -> Flask:
    """Create and configure the Flask app."""
    load_dotenv()

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    app.config.from_object(Config)

    app.config["UPLOAD_FOLDER"] = os.path.join(
        app.root_path, "static", "uploads"
    )
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Tests turn off CSRF and skip startup schema checks.
    if testing:
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
    else:
        from app.models.announcementmodel import AnnouncementModel
        from app.models.donationmodel import DonationModel
        from app.models.emergency_report import EmergencyReport
        from app.models.feedbackmodel import FeedbackModel
        from app.models.notificationmodel import NotificationModel
        from app.models.role import RoleModel
        from app.models.trustedcontactmodel import TrustedContactModel
        from app.models.volunteerprofilemodel import VolunteerProfileModel
        from app.models.user import User
        from app.utils.db_init import ensure_database


        # Create tables at startup so a fresh MySQL database works on first run.
        with app.app_context():
            ensure_database()
            User.ensure_schema()
            RoleModel.ensure_schema()
            EmergencyReport.ensure_schema()
            NotificationModel.ensure_schema()
            AnnouncementModel.ensure_schema()
            TrustedContactModel.ensure_schema()
            VolunteerProfileModel.ensure_schema()
            DonationModel.ensure_schema()
            FeedbackModel.ensure_schema()

    # Ensure the predefined administrator account exists (idempotent).
    try:
        from app.models.user import User as _User

        with app.app_context():
            _User.ensure_admin_account(
                email=app.config.get("ADMIN_EMAIL", ""),
                password=app.config.get("ADMIN_PASSWORD", ""),
                password_hash=app.config.get("ADMIN_PASSWORD_HASH", ""),
            )
    except Exception:
        app.logger.debug("Could not ensure predefined admin account")


    # Enable CSRF protection
    csrf.init_app(app)

    # Register all blueprints
    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)

    # Translation and icon helpers available in every template
    app.jinja_env.globals.update(
        t=t, translate=translate, get_emergency_icon=get_emergency_icon
    )

    # Homepage: Redirect to the active portal dashboard or user login
    @app.route("/")
    def home():
        if session.get("user_id") and session.get("auth_portal") == "admin":
            if session.get("user_role") == "admin":
                return redirect(url_for("admin.dashboard"))
        if session.get("user_id") and session.get("auth_portal") == "user":
            if session.get("user_role") == "user":
                return redirect(url_for("dashboard.index"))
        return redirect(url_for("auth.login"))

    @app.route("/set-language", methods=["POST"])
    def set_language():
        lang = request.form.get("lang")
        if not lang:
            payload = request.get_json(silent=True) or {}
            lang = payload.get("lang")
        if lang in ("en", "ne"):
            session["lang"] = lang
        wants_json = request.is_json or request.accept_mimetypes.best == "application/json"
        if wants_json:
            return jsonify({"lang": get_language()}), 200
        return redirect(request.referrer or url_for("home"))

    # Shared template variables derived from the active authenticated session
    @app.context_processor
    def inject_shared_data():
        from app.utils.heatmap import Heatmap
        from app.utils.safety_data import SafetyData
        from app.models.notificationmodel import NotificationModel

        user_name = "Marco Reyes"
        if app.testing:
            notifications = [
                {
                    "id": alert["id"],
                    "source": "official_alert",
                    "title": alert["title"],
                    "area": alert["area"],
                    "description": alert["description"],
                    "severity": alert["severity"],
                    "link": f"/alerts?type={alert['disaster_type']}&near={alert['zone_id']}",
                    "issued_at": alert["issued_at"],
                    "is_read": False,
                }
                for alert in Heatmap.OFFICIAL_WARNINGS
            ]
            notification_count = len(notifications)
        else:
            user_id = SafetyData.CURRENT_USER["id"]
            NotificationModel.sync_official_alerts(
                Heatmap.OFFICIAL_WARNINGS,
                user_id,
            )
            notifications = NotificationModel.list_for_user(
                user_id,
                limit=5,
            )
            notification_count = NotificationModel.unread_count(user_id)

        is_authenticated = bool(
            session.get("user_id")
            and session.get("auth_portal") in ("user", "admin")
        )
        raw_role = session.get("user_role") if is_authenticated else ""
        is_admin = (
            is_authenticated
            and raw_role == "admin"
            and session.get("auth_portal") == "admin"
        )

        if is_authenticated:
            user_name = session.get("user_name") or "ResponZa User"

        user_name = (
            session.get("user_name") or "ResponZa User"
            if is_authenticated
            else "Guest"
        )

        if is_admin:
            display_role = "Administrator"
        elif is_authenticated:
            display_role = "Registered User"
        else:
            display_role = "Guest"

        theme_preference = "light"
        font_scale = "normal"
        reduce_motion = False
        user_photo_url = None
        account_role = "admin" if is_admin else ("user" if is_authenticated else "")
        user_role_keys = []
        user_role_features = []
        if is_authenticated:
            try:
                from app.models.role import RoleModel
                from app.models.user import User

                account = User.find_by_id(session.get("user_id"))
                if account:
                    saved_theme = account.get("theme_preference") or "light"
                    # Old "high-contrast" values fall back to the light theme.
                    theme_preference = (
                        saved_theme if saved_theme in User.ALLOWED_THEMES else "light"
                    )
                    font_scale = account.get("font_scale") or "normal"
                    reduce_motion = bool(account.get("reduce_motion"))
                    photo = account.get("profile_photo")
                    if photo:
                        user_photo_url = url_for(
                            "static", filename=f"uploads/avatars/{photo}"
                        )
                    if account.get("full_name"):
                        user_name = account["full_name"]
                    account_role = (account.get("role") or account_role or "user").lower()
                    try:
                        user_role_keys = RoleModel.get_user_roles(
                            account.get("id"), account_role
                        )
                        user_role_features = RoleModel.features_for(
                            account_role, user_role_keys
                        )
                        if not is_admin:
                            labels = RoleModel.get_role_labels(user_role_keys)
                            if labels:
                                display_role = ", ".join(labels[:2])
                                if len(labels) > 2:
                                    display_role += f" +{len(labels) - 2}"
                    except Exception:
                        app.logger.debug("Could not load user roles")
                        user_role_keys = ["public"] if not is_admin else []
                        user_role_features = RoleModel.features_for(account_role, user_role_keys)
            except Exception:
                app.logger.debug("Could not load account preferences")

        user_feature_keys = {feature["key"] for feature in user_role_features}

        def has_feature(feature_key: str) -> bool:
            return feature_key in user_feature_keys

        active_announcements = []
        if is_authenticated:
            try:
                from app.models.announcementmodel import AnnouncementModel

                active_announcements = AnnouncementModel.get_active()
            except Exception:
                app.logger.debug("Could not load active announcements")

        return {
            "app_name": app.config["APP_NAME"],
            "region": "Kathmandu Valley region",
            "current_lang": get_language(),
            "icon_instructions_ui": get_icon_instructions_ui(get_language()),
            "emergency_icon_instructions": get_icon_instructions(get_language()),
            "active_announcements": active_announcements,
            "user_name": user_name,
            "user_role": display_role,
            "user_initials": _get_initials(user_name),
            "user_photo_url": user_photo_url,
            "theme_preference": theme_preference,
            "font_scale": font_scale,
            "reduce_motion": reduce_motion,
            "units_on_duty": 247,

            "notifications": notifications,
            "notification_count": notification_count,
            
            "is_authenticated": is_authenticated,
            "is_admin": is_admin,
            "account_role": account_role,
            "user_role_keys": user_role_keys,
            "user_role_features": user_role_features,
            "user_feature_keys": user_feature_keys,
            "has_feature": has_feature,
        }

    @app.after_request
    def disable_protected_cache(response):
        if request.endpoint == "cached_facilities.service_worker":
            # Keep the service worker updateable; the view sets its own header.
            return response
        # Keep logged-in pages out of browser cache after logout.
        if request.endpoint and not request.endpoint.startswith("static"):
            response.headers["Cache-Control"] = (
                "no-store, no-cache, must-revalidate, max-age=0"
            )
            response.headers["Pragma"] = "no-cache"
        return response

    # Custom error pages
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html", active_nav=""), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("500.html", active_nav=""), 500

    return app
