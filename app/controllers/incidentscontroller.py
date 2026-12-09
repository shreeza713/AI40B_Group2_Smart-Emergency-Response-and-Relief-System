"""Incident queue and detail controllers (/incidents)."""

from flask import abort, flash, redirect, render_template, request, url_for
from flask.views import MethodView

from app.models.incidentmessagemodel import IncidentMessageModel
from app.models.reportmodel import ReportModel
from app.utils.incidents_data import IncidentsData


class IncidentsView(MethodView):
    """Render the incident queue with hazard reports."""

    def get(self):
        hazards = ReportModel.hazard_reports()
        incidents = IncidentsData.get_incidents()
        chat_incident_id = request.args.get("chat_incident", "")
        requested_unit = request.args.get("unit", "")
        chats = {}

        for incident in incidents:
            units = incident["units"]
            unit_names = [unit["name"] for unit in units]
            selected_unit = (
                requested_unit
                if incident["id"] == chat_incident_id
                and requested_unit in unit_names
                else (unit_names[0] if unit_names else "")
            )
            chats[incident["id"]] = {
                "unit": selected_unit,
                "messages": IncidentMessageModel.get_for_unit(
                    incident["id"], selected_unit
                ),
            }

        pending_hazards = [
            hazard for hazard in hazards
            if hazard.get("status") == "Pending Verification"
        ]

        verified_hazards = [
            hazard for hazard in hazards
            if hazard.get("status") == "Verified"
        ]

        return render_template(
            "incidents.html",
            active_nav="incidents",
            incidents=incidents,
            chats=chats,
            open_chat_incident=chat_incident_id,
            hazard_reports=hazards,
            pending_hazards=pending_hazards,
            verified_hazards=verified_hazards,
        )


class IncidentDetailView(MethodView):
    """Render one incident detail page."""

    def get(self, incident_id):
        incident = IncidentsData.get_incident(incident_id)

        if incident is None:
            abort(404)

        elapsed = IncidentsData.get_elapsed_seconds()
        assigned_units = incident["units"]
        requested_unit = request.args.get("unit", "")
        selected_unit = next(
            (unit["name"] for unit in assigned_units
             if unit["name"] == requested_unit),
            assigned_units[0]["name"] if assigned_units else "",
        )

        return render_template(
            "incident_detail.html",
            active_nav="incidents",
            incident=incident,
            elapsed=elapsed,
            elapsed_label=IncidentsData.format_elapsed(elapsed),
            reported_ago=IncidentsData.get_reported_ago(),
            selected_unit=selected_unit,
            messages=IncidentMessageModel.get_for_unit(
                incident_id, selected_unit
            ),
        )

    def post(self, incident_id):
        incident = IncidentsData.get_incident(incident_id)

        if incident is None:
            abort(404)

        unit_name = request.form.get("unit", "").strip()
        message = request.form.get("message", "").strip()
        return_to_queue = request.form.get("return_to") == "queue"
        assigned_units = {unit["name"] for unit in incident["units"]}

        if unit_name not in assigned_units:
            flash("Choose an assigned responder to message.", "error")
            return self._chat_redirect(
                incident_id, unit_name, return_to_queue
            )

        if not message or len(message) > IncidentMessageModel.MAX_MESSAGE_LENGTH:
            flash(
                "Enter a message of 1 to "
                f"{IncidentMessageModel.MAX_MESSAGE_LENGTH} characters.",
                "error",
            )
            return self._chat_redirect(
                incident_id, unit_name, return_to_queue
            )

        IncidentMessageModel.create(incident_id, unit_name, message)
        flash("Message sent to the assigned responder.", "success")
        return self._chat_redirect(incident_id, unit_name, return_to_queue)

    @staticmethod
    def _chat_redirect(incident_id, unit_name, return_to_queue):
        if return_to_queue:
            return redirect(
                url_for(
                    "incidents.index",
                    chat_incident=incident_id,
                    unit=unit_name,
                )
                + f"#chat-{incident_id}"
            )

        return redirect(
            url_for(
                "incidents.detail",
                incident_id=incident_id,
                unit=unit_name,
            )
            + "#chat"
        )
