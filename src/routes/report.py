"""Report page routes (/report)."""

from flask import Blueprint, render_template

report_bp = Blueprint("report", __name__, url_prefix="/report")


@report_bp.route("/", strict_slashes=False)
def index():
    return render_template("report.html", active_nav="report")
