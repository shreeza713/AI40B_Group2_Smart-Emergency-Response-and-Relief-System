from flask import Blueprint, render_template

from app.utils.media_data import REPORTS, sorted_reports

incidents_bp = Blueprint("incidents", __name__, url_prefix="/incidents")


@incidents_bp.route("/", strict_slashes=False)
def index():
    return render_template("incidents.html", active_nav="incidents", reports=sorted_reports())


@incidents_bp.route("/<ref>")
def view(ref):
    report = REPORTS.get(ref)
    status = 200 if report else 404
    return render_template("incident_view.html", active_nav="incidents", report=report, loc=report), status
