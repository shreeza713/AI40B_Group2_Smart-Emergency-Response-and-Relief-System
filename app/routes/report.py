from flask import Blueprint

from app.controllers.reportcontroller import ReportController


class ReportRoutes:
    def __init__(self):
        self.bp = Blueprint("report", __name__, url_prefix="/report")
        self.controller = ReportController()

    def register(self):
        self.bp.route("/", endpoint="index", strict_slashes=False)(
            self.controller.index
        )
        self.bp.route("/sos", endpoint="sos", methods=["GET", "POST"])(
            self.controller.sos
        )
        self.bp.route("/sos/sent/<ref>", endpoint="sos_sent")(
            self.controller.sos_sent
        )
        self.bp.route("/media", endpoint="media", methods=["GET", "POST"])(
            self.controller.media
        )
        self.bp.route("/media/sent/<ref>", endpoint="media_sent")(
            self.controller.media_sent
        )
        return self.bp
