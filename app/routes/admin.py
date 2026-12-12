from flask import Blueprint

from app.controllers.admincontroller import AdminController


class AdminRoutes:
    def __init__(self):
        self.bp = Blueprint("admin", __name__, url_prefix="/admin")
        self.controller = AdminController()

    def register(self):
        self.bp.route("/", endpoint="index", strict_slashes=False)(
            self.controller.index
        )
        self.bp.route(
            "/reports/<ref>/severity",
            methods=["POST"],
            endpoint="override_severity",
        )(self.controller.override_severity)
        return self.bp
