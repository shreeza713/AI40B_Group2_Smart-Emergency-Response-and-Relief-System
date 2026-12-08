import os

from flask import Flask, redirect, render_template, session, url_for
from flask_wtf.csrf import CSRFProtect

import config
from app.models.database import Database
from app.routes.admin import AdminRoutes
from app.routes.incidents import IncidentRoutes
from app.routes.pages import PageRoutes
from app.routes.report import ReportRoutes
from app.routes.user import UserRoutes

csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024
    app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    csrf.init_app(app)

    with app.app_context():
        Database.create_tables()

    app.register_blueprint(ReportRoutes().register())
    app.register_blueprint(IncidentRoutes().register())
    app.register_blueprint(UserRoutes().register())
    app.register_blueprint(AdminRoutes().register())
    for blueprint in PageRoutes().register():
        app.register_blueprint(blueprint)

    @app.route("/")
    def root():
        return redirect(url_for("report.index"))

    @app.context_processor
    def shared_data():
        name = session.get("user_name", "Yusna")
        role = session.get("user_role", "Field Coordinator").title()
        parts = [part[0].upper() for part in name.split() if part]
        return {
            "app_name": "ResponZa",
            "region": "Kathmandu Valley region",
            "user_name": name,
            "user_role": role,
            "user_initials": "".join(parts[:2]) or "Y",
            "units_on_duty": 247,
            "current_user": name if session.get("user_id") else None,
        }

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html", active_nav=""), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("500.html", active_nav=""), 500

    return app
