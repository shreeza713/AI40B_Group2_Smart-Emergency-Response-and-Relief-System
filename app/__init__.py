"""
Main Flask application setup for ResponZa.
"""

import os
from urllib.parse import urlparse

from dotenv import load_dotenv
from flask import Flask, g, jsonify, make_response, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect

from config import Config
from app.routes import ALL_BLUEPRINTS
from app.routes.metrics_routes import MetricsRoutes
from app.utils.auth_guards import login_required
from app.utils.emergency_icons import (
    get_emergency_icon,
    get_emergency_icon_instructions,
    get_icon_for_category,
    get_icon_instructions,
    get_icon_instructions_ui,
)
from app.utils.translations import (
    LANGUAGE_COOKIE_NAME,
    LANGUAGE_METADATA,
    SUPPORTED_LANGUAGES,
    get_all_translations,
    normalize_language,
    resolve_language,
    translate,
)
from app.utils.i18n import get_language, t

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
    app.config.setdefault("ALLOW_ANONYMOUS", False)

    app.config["UPLOAD_FOLDER"] = os.path.join(
        app.root_path, "static", "uploads"
    )
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Tests turn off CSRF and skip startup schema checks.
    if testing:
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
    else:
        from app.models.first_aid import FirstAidGuide
        from app.models.announcementmodel import AnnouncementModel
        from app.models.donationmodel import DonationModel
        from app.models.emergency_report import EmergencyReport
        from app.models.feedbackmodel import FeedbackModel
        from app.models.notificationmodel import NotificationModel
        from app.models.Responsetimemetric import ResponseTimeMetric
        from app.models.sheltermodel import ShelterModel
        from app.models.role import RoleModel
        from app.models.hazardreportmodel import CommunityHazardModel
        from app.models.notificationpreferencemodel import NotificationPreferenceModel
        from app.models.trustedcontactmodel import TrustedContactModel
        from app.models.usermessagemodel import UserMessageModel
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
            try:
                FirstAidGuide.ensure_schema_and_seed()
            except Exception:
                app.logger.warning("Skipping automatic first_aid_guides seeding")
            AnnouncementModel.ensure_schema()
            TrustedContactModel.ensure_schema()
            VolunteerProfileModel.ensure_schema()
            ShelterModel.ensure_schema()
            DonationModel.ensure_schema()
            FeedbackModel.ensure_schema()
            ResponseTimeMetric.ensure_schema()
            ResponseTimeMetric.seed_reference_data()
            UserMessageModel.ensure_schema()
            CommunityHazardModel.ensure_schema()
            NotificationPreferenceModel.ensure_schema()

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

    # Load saved responder assignments so dispatch tracking survives restarts.
    try:
        from app.models.assignmentmodel import AssignmentModel

        with app.app_context():
            AssignmentModel.ensure_schema()
            AssignmentModel.load_from_db()
    except Exception:
        app.logger.debug("Could not load responder assignments")

    # Enable CSRF protection
    csrf.init_app(app)

    # Register all blueprints
    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)
    app.register_blueprint(MetricsRoutes().blueprint)

    def _safe_redirect_target(raw_target: str | None) -> str:
        candidate = raw_target or request.referrer or url_for("home")
        parsed = urlparse(candidate)
        if parsed.netloc and parsed.netloc != request.host:
            return url_for("home")
        if parsed.path.startswith("/") and not parsed.path.startswith("//"):
            return parsed.path + (f"?{parsed.query}" if parsed.query else "")
        return url_for("home")

    def _apply_language_cookie(response, lang: str):
        response.set_cookie(
            LANGUAGE_COOKIE_NAME,
            lang,
            max_age=60 * 60 * 24 * 365,
            samesite="Lax",
            httponly=False,
        )
        return response

    def _persist_user_language(lang: str) -> None:
        user_id = session.get("user_id")
        if user_id:
            from app.models.user import User

            User.update_preferred_language(user_id, lang)

    @app.before_request
    def sync_language_context():
        requested = request.args.get("lang")
        session_lang = session.get("lang")
        cookie_lang = request.cookies.get(LANGUAGE_COOKIE_NAME)

        if requested and requested.strip().lower() in SUPPORTED_LANGUAGES:
            active = normalize_language(requested)
            session["lang"] = active
            _persist_user_language(active)
        elif session_lang in SUPPORTED_LANGUAGES:
            active = session_lang
        elif cookie_lang in SUPPORTED_LANGUAGES:
            active = cookie_lang
            session["lang"] = active
        elif session.get("user_id"):
            from app.models.user import User

            db_lang = User.get_preferred_language(session["user_id"])
            active = normalize_language(db_lang)
            if db_lang in SUPPORTED_LANGUAGES:
                session["lang"] = active
        else:
            active = resolve_language()

        g.current_lang = active

    @app.route("/set-language", methods=["POST"])
    def set_language():
        payload = request.get_json(silent=True) or {}
        raw_lang = payload.get("lang") or request.form.get("lang")
        lang = normalize_language(raw_lang)
        session["lang"] = lang
        g.current_lang = lang
        _persist_user_language(lang)

        if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
            response = make_response(
                jsonify(
                    {
                        "status": "ok",
                        "lang": lang,
                        "message": translate(f"language.switched_{lang}", lang),
                    }
                )
            )
            return _apply_language_cookie(response, lang)

        response = make_response(redirect(_safe_redirect_target(request.form.get("next"))))
        return _apply_language_cookie(response, lang)

    @app.route("/language/<lang_code>", methods=["GET"])
    def switch_language(lang_code: str):
        lang = normalize_language(lang_code)
        session["lang"] = lang
        g.current_lang = lang
        _persist_user_language(lang)
        response = make_response(redirect(_safe_redirect_target(request.args.get("next"))))
        return _apply_language_cookie(response, lang)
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

    # Frontend-only demonstration route for US 6.3 (static dummy data in template/JS)
    @app.route("/hospitals")
    @app.route("/hospital-resources")
    @login_required
    def hospital_resources():
        return render_template("hospital_resources.html", active_nav="hospitals")

    # Shared template variables derived from the active authenticated session
    @app.context_processor
    def inject_shared_data():
        from app.utils.heatmap import Heatmap
        from app.utils.safety_data import SafetyData
        from app.models.notificationmodel import NotificationModel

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

        user_name = (
            session.get("user_name") or "ResponZa User"
            if is_authenticated
            else "Guest"
        )
        current_lang = normalize_language(
            getattr(g, "current_lang", None)
            or session.get("lang")
            or request.cookies.get(LANGUAGE_COOKIE_NAME)
        )

        if is_admin:
            display_role = translate("topbar.role_admin", current_lang)
        elif is_authenticated:
            display_role = translate("topbar.role_user", current_lang)
        else:
            display_role = translate("topbar.role_guest", current_lang)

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
                            labels = [
                                translate("roles.name_" + role_key, current_lang)
                                for role_key in RoleModel.normalize_roles(user_role_keys)
                            ]
                            if labels:
                                display_role = ", ".join(labels[:2])
                                if len(labels) > 2:
                                    display_role += f" +{len(labels) - 2}"
                    except Exception:
                        app.logger.debug("Could not load user roles")
                        user_role_keys = [RoleModel.DEFAULT_ROLE_KEY] if not is_admin else []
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
            "region": translate("topbar.region", current_lang),
            "current_lang": current_lang,
            "t": lambda key, **kw: translate(key, current_lang, **kw),
            "translate": translate,
            "translations": get_all_translations(current_lang),
            "language_meta": LANGUAGE_METADATA,
            "icon_instructions_ui": get_icon_instructions_ui(current_lang),
            "emergency_icon_instructions": get_emergency_icon_instructions(current_lang),
            "get_emergency_icon": lambda category: get_icon_for_category(category, current_lang),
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
        session_lang = session.get("lang")
        if session_lang in SUPPORTED_LANGUAGES and request.cookies.get(LANGUAGE_COOKIE_NAME) != session_lang:
            _apply_language_cookie(response, session_lang)
        return response

    # Custom error pages
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html", active_nav=""), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("500.html", active_nav=""), 500

    return app