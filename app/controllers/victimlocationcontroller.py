"""Victim live location controllers (US 3.1)."""

from flask import current_app, jsonify, render_template, request, session
from flask.views import MethodView

from app.models.emergency_report import EmergencyReport
from app.models.victimlocationmodel import VictimLocationModel
from app.utils.auth_guards import admin_required, login_required


def _own_active_report(reference_id):
    report = EmergencyReport.find_by_reference_id(reference_id)
    if not report or report["user_id"] != session.get("user_id"):
        return None
    if report["status"] in ("Resolved", "Closed"):
        return None
    return report


class ShareLocationView(MethodView):
    """The reporter sends (POST) or stops sharing (DELETE) their position."""

    decorators = [login_required]

    def post(self, reference_id):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Send latitude and longitude as JSON."), 400
        ok, lat, lng, error = EmergencyReport.validate_coordinates(
            data.get("lat"), data.get("lng")
        )
        if not ok or lat is None:
            return jsonify(error=error or "Location is required."), 400
        try:
            accuracy = min(max(int(float(data.get("accuracy"))), 0), 100000)
        except (TypeError, ValueError, OverflowError):
            accuracy = None

        report = _own_active_report(reference_id)
        if not report:
            return jsonify(error="No active report found for your account."), 404
        VictimLocationModel.save(report["id"], lat, lng, accuracy)
        return jsonify(saved=True)

    def delete(self, reference_id):
        report = _own_active_report(reference_id)
        if not report:
            return jsonify(error="No active report found for your account."), 404
        VictimLocationModel.delete(report["id"])
        return jsonify(saved=False)


class VictimMapView(MethodView):
    decorators = [admin_required]

    def get(self):
        return render_template("victim_live_map.html", active_nav="victim_map")


class VictimFeedView(MethodView):
    decorators = [admin_required]

    def get(self):
        try:
            return jsonify(victims=VictimLocationModel.list_active())
        except Exception:
            current_app.logger.exception("Victim location feed failed")
            return jsonify(error="Unable to load victim locations."), 503