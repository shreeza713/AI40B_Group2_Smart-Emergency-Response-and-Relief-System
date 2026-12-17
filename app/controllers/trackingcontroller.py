"""Emergency tracking controllers (/track-emergency, /update-emergency)."""

from flask import flash, redirect, render_template, request, url_for
from flask.views import MethodView

from app.models.trackingmodel import TrackingModel
from app.utils.auth_guards import login_required


class TrackEmergencyView(MethodView):
    """Render the emergency tracking page for one request."""

    decorators = [login_required]

    def get(self, request_id):
        emergency = TrackingModel.get(request_id)

        if not emergency:
            flash("Emergency request not found.", "error")
            return redirect(url_for("dashboard.index"))

        return render_template(
            "track_emergency.html",
            emergency=emergency,
            request_id=request_id,
            statuses=TrackingModel.STATUSES,
        )


class UpdateEmergencyView(MethodView):
    """Apply a status / ETA update to an emergency request."""

    decorators = [login_required]

    def post(self, request_id):
        if not TrackingModel.get(request_id):
            flash("Emergency request not found.", "error")
            return redirect(url_for("dashboard.index"))

        new_status = request.form.get("status")
        new_eta = request.form.get("eta", "").strip()

        if TrackingModel.update(request_id, new_status, new_eta) is None:
            flash("Invalid emergency status.", "error")
            return redirect(
                url_for("tracking.track_emergency", request_id=request_id)
            )

        flash("Emergency request updated successfully.", "success")
        return redirect(
            url_for("tracking.track_emergency", request_id=request_id)
        )
