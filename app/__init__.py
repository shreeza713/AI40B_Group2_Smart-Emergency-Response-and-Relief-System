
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
from app.utils.auth_guards import login_required
from app.utils.emergency_icons import (
    get_emergency_icon_instructions,
    get_icon_for_category,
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

    if testing:
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
    else:
        from app.models.first_aid import FirstAidGuide
        from app.models.notificationmodel import NotificationModel

        with app.app_context():
            NotificationModel.ensure_schema()
            try:
                FirstAidGuide.ensure_schema_and_seed()
            except Exception:
                app.logger.warning("Skipping automatic first_aid_guides seeding")

    # Enable CSRF protection
    csrf.init_app(app)

    # Register all blueprints
    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)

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

        return {
            "app_name": app.config["APP_NAME"],
            "region": translate("topbar.region", current_lang),
            "user_name": user_name,
            "user_role": display_role,
            "user_initials": _get_initials(user_name),
            "units_on_duty": 247,
            "notifications": notifications,
            "notification_count": notification_count,
            "is_authenticated": is_authenticated,
            "is_admin": is_admin,
            "current_lang": current_lang,
            "t": lambda key, **kw: translate(key, current_lang, **kw),
            "translate": translate,
            "translations": get_all_translations(current_lang),
            "language_meta": LANGUAGE_METADATA,
            "emergency_icon_instructions": get_emergency_icon_instructions(current_lang),
            "icon_instructions_ui": get_icon_instructions_ui(current_lang),
            "get_emergency_icon": lambda category: get_icon_for_category(category, current_lang),
        }

    @app.after_request
    def disable_protected_cache(response):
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
