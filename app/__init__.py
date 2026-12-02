"""ResponZa Flask application factory."""

import os

from dotenv import load_dotenv
from flask import Flask, render_template

from app.config import CONFIG_MAP
from app.extensions import csrf
from app.routes import main_bp, security_bp


def _get_initials(full_name: str) -> str:
    parts = [p[0].upper() for p in full_name.split() if p]
    return "".join(parts[:2]) or "MR"


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    load_dotenv()

    app = Flask(__name__)
    env_name = config_name or os.environ.get("FLASK_ENV", "default")
    config_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["default"])
    app.config.from_object(config_cls)

    # Initialize extensions
    csrf.init_app(app)

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(security_bp)

    # Shared template context for the application shell
    @app.context_processor
    def inject_shell_context():
        user_name = "Marco Reyes"
        return {
            "app_name": app.config.get("APP_NAME", "ResponZa"),
            "region": "Kathmandu Valley region",
            "user_name": user_name,
            "user_role": "Field Coordinator",
            "user_initials": _get_initials(user_name),
            "units_on_duty": 247,
        }

    # Custom error pages
    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html", active_nav=""), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template("errors/500.html", active_nav=""), 500

    return app
