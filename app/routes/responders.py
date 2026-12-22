
from flask import Blueprint

from app.controllers.responderscontroller import RespondersController
from app.utils.auth_guards import admin_required


responders_bp = Blueprint(
    "responders",
    __name__,
    url_prefix="/responders"
)

responders_bp.add_url_rule(
    "/",
    view_func=admin_required(RespondersController.index),
    methods=["GET"]
)

responders_bp.add_url_rule(
    "/assign",
    view_func=admin_required(RespondersController.assign),
    methods=["POST"]
)

responders_bp.add_url_rule(
    "/respond/<int:assignment_id>",
    view_func=admin_required(RespondersController.respond),
    methods=["POST"]
)
