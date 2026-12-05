import os

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, url_for
from flask_wtf.csrf import CSRFProtect

from config import Config
from app.routes import ALL_BLUEPRINTS

csrf = CSRFProtect()


def _get_initials(full_name: str) -> str:
    parts = [p[0].upper() for p in full_name.split() if p]
    return "".join(parts[:2]) or "MR"


def create_app(testing: bool = False) -> Flask:
    load_dotenv()

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(Config)
    app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    if testing:
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False

    csrf.init_app(app)

    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)

    @app.route("/")
    def root():
        return redirect(url_for("report.index"))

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

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html", active_nav=""), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("500.html", active_nav=""), 500

    return app
