
from flask import Blueprint
from app.controllers.accessibilitycontroller import AccessibilityController

accessibility_bp = Blueprint(
    "accessibility",
    __name__,
    url_prefix="/accessibility"
)

accessibility_bp.add_url_rule(
    "/",
    view_func=AccessibilityController.index,
    methods=["GET"]
)

accessibility_bp.add_url_rule(
    "/save",
    view_func=AccessibilityController.save_settings,
    methods=["POST"]
)
