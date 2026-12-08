from flask import Blueprint

from app.controllers.incidentcontroller import IncidentController


class IncidentRoutes:
    def __init__(self):
        self.bp = Blueprint("incidents", __name__, url_prefix="/incidents")
        self.controller = IncidentController()

    def register(self):
        self.bp.route("/", endpoint="index", strict_slashes=False)(
            self.controller.index
        )
        self.bp.route("/<ref>", endpoint="view")(self.controller.view)
        return self.bp
