from flask import Blueprint, render_template, request
from controllers.navigationcontroller import NavigationController

navigation_bp = Blueprint("navigation_bp", __name__)


@navigation_bp.route("/navigation", methods=["GET"])
def navigation_page():
    context = NavigationController.build_navigation_context(request.args)
    return render_template("navigation.html", **context)