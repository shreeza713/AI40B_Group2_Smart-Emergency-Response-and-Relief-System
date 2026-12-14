
from flask import Blueprint

from app.controllers.responderscontroller import RespondersController


responders_bp = Blueprint(
    "responders",
    __name__,
    url_prefix="/responders"
)

responders_bp.add_url_rule(
    "/",
    view_func=RespondersController.index,
    methods=["GET"]
)

responders_bp.add_url_rule(
    "/assign",
    view_func=RespondersController.assign,
    methods=["POST"]
)

responders_bp.add_url_rule(
    "/respond/<int:assignment_id>",
    view_func=RespondersController.respond,
    methods=["POST"]
)
