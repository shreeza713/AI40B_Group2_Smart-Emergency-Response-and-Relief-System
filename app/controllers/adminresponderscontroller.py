"""Admin-only responder recommendation controllers (/admin/responders)."""

from flask import current_app, flash, redirect, render_template, request, url_for
from flask.views import MethodView

from app.controllers.responderscontroller import RespondersController
from app.models.assignmentmodel import AssignmentModel
from app.models.respondermodel import ResponderModel
from app.utils.auth_guards import admin_required


class AdminRespondersView(MethodView):
    """Show nearby suitable responder recommendations for admins."""

    decorators = [admin_required]

    def get(self):
        incident, recommendations = RespondersController.get_recommendations()
        return render_template(
            "admin_responders.html",
            active_nav="admin_responders",
            incident=incident,
            recommendations=recommendations,
            assignments=AssignmentModel.get_all(),
        )


class AdminResponderAssignView(MethodView):
    """Assign a recommended responder to the current incident (admin)."""

    decorators = [admin_required]

    def post(self):
        responder_id = request.form.get("responder_id", type=int)

        responder = ResponderModel.get_by_id(responder_id)

        incident, recommendations = RespondersController.get_recommendations()

        if not responder or not any(
            r["id"] == responder_id for r in recommendations
        ):
            flash("Responder is unavailable or unsuitable.", "error")
            return redirect(url_for("admin_responders.index"))

        if any(
            a["responder_id"] == responder_id
            and a["incident_id"] == incident["id"]
            and a["status"] in ["Pending", "Accepted", "En Route"]
            for a in AssignmentModel.get_all()
        ):
            flash("Responder already assigned to this incident.", "error")
            return redirect(url_for("admin_responders.index"))

        AssignmentModel.create(incident["id"], responder)

        flash("Responder assigned successfully!", "success")

        return redirect(url_for("admin_responders.index"))


class AdminResponderRespondView(MethodView):
    """Let a responder accept or decline an assignment (admin view)."""

    decorators = [admin_required]

    def post(self, assignment_id: int):
        decision = request.form.get("decision") or request.form.get("response")
        if decision and decision.lower() in ("accepted", "accept"):
            decision = "accept"
        elif decision and decision.lower() in ("declined", "decline"):
            decision = "decline"

        if decision == "accept":
            status = "Accepted"
        elif decision == "decline":
            status = "Declined"
        else:
            flash("Invalid decision.", "error")
            return redirect(url_for("admin_responders.index"))

        success = AssignmentModel.update(assignment_id, status)

        if success:
            flash("Assignment " + status.lower() + "!", "success")
        else:
            flash("Unable to update assignment.", "error")

        return redirect(url_for("admin_responders.index"))
