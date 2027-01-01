"""Admin-only responder recommendation controllers (/admin/responders)."""

from flask import current_app, flash, redirect, render_template, request, url_for
from flask.views import MethodView

from app.controllers.responderscontroller import RespondersController
from app.models.assignmentmodel import AssignmentModel
from app.models.emergency_report import EmergencyReport
from app.models.respondermodel import ResponderModel
from app.utils.auth_guards import admin_required


class AdminRespondersView(MethodView):
    """Show nearby suitable responder recommendations for admins."""

    decorators = [admin_required]

    def get(self):
        reports = []
        try:
            reports = [
                report
                for report in EmergencyReport.admin_list(status="all")
                if report.get("status") not in ("Resolved", "Closed")
                and not report.get("is_spam")
                and not report.get("is_false")
            ]
        except Exception:
            current_app.logger.exception("Failed to load reports for dispatch")

        selected_id = request.args.get("report_id", type=int)
        selected_report = None
        if selected_id:
            try:
                selected_report = EmergencyReport.find_admin_by_id(selected_id)
            except Exception:
                current_app.logger.exception(
                    "Failed to load report %s for dispatch", selected_id
                )

        if not selected_report and reports:
            selected_id = reports[0]["id"]
            try:
                selected_report = EmergencyReport.find_admin_by_id(selected_id)
            except Exception:
                selected_report = reports[0]

        if selected_report:
            incident, recommendations = RespondersController.get_recommendations_for_report(
                selected_report
            )
        else:
            selected_id = None
            incident, recommendations = RespondersController.get_recommendations()

        all_assignments = AssignmentModel.get_all()
        try:
            responders = ResponderModel.get_all()
        except Exception:
            responders = []

        tracking = []
        for responder in responders:
            active = [
                assignment
                for assignment in all_assignments
                if assignment["responder_id"] == responder["id"]
                and assignment["status"] in ("Pending", "Accepted", "En Route")
            ]
            tracking.append(
                {
                    **responder,
                    "workload": len(active),
                    "active_assignments": active,
                }
            )

        assignment_summary = {
            "total_responders": len(tracking),
            "available_responders": sum(
                1 for responder in tracking if responder["available"]
            ),
            "assigned": sum(
                1
                for assignment in all_assignments
                if assignment["status"] == "Accepted"
            ),
            "pending": sum(
                1
                for assignment in all_assignments
                if assignment["status"] == "Pending"
            ),
            "declined": sum(
                1
                for assignment in all_assignments
                if assignment["status"] == "Declined"
            ),
        }

        return render_template(
            "admin_responders.html",
            active_nav="admin_responders",
            incident=incident,
            reports=reports,
            selected_report_id=selected_id,
            recommendations=recommendations,
            assignments=sorted(
                all_assignments,
                key=lambda assignment: assignment.get("id") or 0,
                reverse=True,
            ),
            responder_tracking=tracking,
            assignment_summary=assignment_summary,
        )


class AdminResponderAssignView(MethodView):
    """Assign a recommended responder to the current incident (admin)."""

    decorators = [admin_required]

    def post(self):
        responder_id = request.form.get("responder_id", type=int)
        report_id = request.form.get("report_id", type=int)

        responder = ResponderModel.get_by_id(responder_id)

        selected_report = None
        if report_id:
            try:
                selected_report = EmergencyReport.find_admin_by_id(report_id)
            except Exception:
                selected_report = None

        if selected_report:
            incident, recommendations = RespondersController.get_recommendations_for_report(
                selected_report
            )
        else:
            incident, recommendations = RespondersController.get_recommendations()

        if not responder or not any(
            r["id"] == responder_id for r in recommendations
        ):
            flash("Responder is unavailable or unsuitable.", "error")
            return redirect(
                url_for("admin_responders.index", report_id=report_id or None)
            )

        if any(
            a["responder_id"] == responder_id
            and a["incident_id"] == incident["id"]
            and a["status"] in ["Pending", "Accepted", "En Route"]
            for a in AssignmentModel.get_all()
        ):
            flash("Responder already assigned to this incident.", "error")
            return redirect(
                url_for("admin_responders.index", report_id=report_id or None)
            )

        # The admin click is the approval step, so the assignment is active now.
        incident_label = " ".join(
            part
            for part in (
                incident.get("reference_id") or "",
                incident.get("location") or "",
            )
            if part
        ) or f"#{incident['id']}"
        AssignmentModel.create(
            incident["id"],
            responder,
            status="Accepted",
            incident_label=incident_label,
        )

        flash("Responder approved and assigned successfully!", "success")

        return redirect(
            url_for("admin_responders.index", report_id=report_id or None)
        )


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
