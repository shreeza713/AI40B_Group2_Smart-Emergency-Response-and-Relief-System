from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from app.utils.media_data import REPORTS, check_files, create_report, save_media
from app.utils.sos_data import (
    ALERTS,
    DEFAULT_LOCATION,
    EMERGENCY_TYPES,
    create_sos_alert,
    heard_trigger,
)

report_bp = Blueprint("report", __name__, url_prefix="/report")


@report_bp.route("/", strict_slashes=False)
def index():
    return render_template("report.html", active_nav="report")


@report_bp.route("/sos", methods=["GET", "POST"])
def sos():
    error = None
    selected = "not-sure"
    command = ""

    if request.method == "POST":
        selected = request.form.get("etype", "not-sure")
        mode = request.form.get("mode", "tap")
        command = request.form.get("command", "").strip()

        if mode == "voice" and not heard_trigger(command):
            error = 'No trigger word heard. Say or type "help", "SOS" or "emergency" in the voice box.'
        else:
            alert = create_sos_alert(selected, mode, command)
            return redirect(url_for("report.sos_sent", ref=alert["ref"]))

    return render_template(
        "sos.html",
        active_nav="report",
        types=EMERGENCY_TYPES,
        selected=selected,
        command=command,
        error=error,
        loc=DEFAULT_LOCATION,
    )


@report_bp.route("/sos/sent/<ref>")
def sos_sent(ref):
    alert = ALERTS.get(ref)
    status = 200 if alert else 404
    return (
        render_template(
            "sos_sent.html",
            active_nav="report",
            alert=alert,
            loc=DEFAULT_LOCATION,
        ),
        status,
    )


@report_bp.route("/media", methods=["GET", "POST"])
def media():
    if request.method == "GET":
        return render_template(
            "media.html",
            active_nav="report",
            types=EMERGENCY_TYPES,
            selected="not-sure",
            loc=DEFAULT_LOCATION,
        )

    files = request.files.getlist("media")
    ok_files, error = check_files(files)
    wants_json = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if error:
        if wants_json:
            return jsonify({"ok": False, "error": error}), 400
        return render_template(
            "media.html",
            active_nav="report",
            types=EMERGENCY_TYPES,
            selected=request.form.get("etype", "not-sure"),
            loc=DEFAULT_LOCATION,
            error=error,
        ), 400

    compressed_names = set(request.form.getlist("compressed_names"))
    saved = save_media(ok_files, current_app.config["UPLOAD_FOLDER"], compressed_names)
    report = create_report(
        request.form.get("etype", "not-sure"),
        request.form.get("description", ""),
        saved,
    )

    if wants_json:
        return jsonify({"ok": True, "redirect": url_for("report.media_sent", ref=report["ref"])})
    return redirect(url_for("report.media_sent", ref=report["ref"]))


@report_bp.route("/media/sent/<ref>")
def media_sent(ref):
    report = REPORTS.get(ref)
    status = 200 if report else 404
    return (
        render_template("media_sent.html", active_nav="report", report=report, loc=report or DEFAULT_LOCATION),
        status,
    )
