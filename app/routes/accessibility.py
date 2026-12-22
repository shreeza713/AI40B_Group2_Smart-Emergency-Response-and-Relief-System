
from flask import Blueprint, render_template
from app.controllers.accessibilitycontroller import AccessibilityController

accessibility_bp = Blueprint(
    "accessibility",
    __name__,
    url_prefix="/accessibility"
)


@accessibility_bp.route("/", methods=["GET"])
def index():
    settings = AccessibilityController.index()

    return render_template(
        "accessibility/index.html",
        settings=settings
    )


@accessibility_bp.route("/save", methods=["POST"])
def save_settings():
    return AccessibilityController.save_settings()

