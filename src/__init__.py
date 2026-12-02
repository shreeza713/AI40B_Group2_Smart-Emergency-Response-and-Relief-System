"""
Main Flask application setup for ResponZa.
"""

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect

from config import Config
from src.routes import ALL_BLUEPRINTS

csrf = CSRFProtect()


def _get_initials(full_name: str) -> str:
    parts = [p[0].upper() for p in full_name.split() if p]
    return "".join(parts[:2]) or "MR"


def create_app(testing: bool = False) -> Flask:
    """Create and configure the Flask app."""
    load_dotenv()

    # Tell Flask that templates/ and static/ live inside src/
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(Config)

    if testing:
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False

    # Enable CSRF protection for all POST forms
    csrf.init_app(app)

    # Register every route file listed in src/routes/__init__.py
    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)

    # Variables available automatically in every HTML template
    @app.context_processor
    def inject_shared_data():
        user_name = "Marco Reyes"
        return {
            "app_name": app.config["APP_NAME"],
            "region": "Kathmandu Valley region",
            "user_name": user_name,
            "user_role": "Field Coordinator",
            "user_initials": _get_initials(user_name),
            "units_on_duty": 247,
        }

    # Custom error pages
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html", active_nav=""), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("500.html", active_nav=""), 500

    return app
