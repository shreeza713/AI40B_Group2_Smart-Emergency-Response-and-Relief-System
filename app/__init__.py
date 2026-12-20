
"""
Main Flask application setup for ResponZa.
"""

import os

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect

from config import Config
from app.routes import ALL_BLUEPRINTS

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
        from app.models.notificationmodel import NotificationModel
        from app.models.user import User


        with app.app_context():
            User.ensure_schema()
            NotificationModel.ensure_schema()


    # Enable CSRF protection
    csrf.init_app(app)

    # Register all blueprints
    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)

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


        return {
            "app_name": app.config["APP_NAME"],
            "region": "Kathmandu Valley region",
            "user_name": user_name,
            "user_role": display_role,
            "user_initials": _get_initials(user_name),
            "units_on_duty": 247,

            "notifications": notifications,
            "notification_count": notification_count,
            
            "is_authenticated": is_authenticated,
            "is_admin": is_admin,
        }

    @app.after_request
    def disable_protected_cache(response):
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
