"""Admin page routes (/admin)."""

from flask import Blueprint, render_template

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/", strict_slashes=False)
def index():
    return render_template("admin.html", active_nav="admin")
