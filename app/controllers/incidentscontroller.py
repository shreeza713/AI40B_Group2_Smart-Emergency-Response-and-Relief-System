"""Incident queue and detail controllers (/incidents)."""

from datetime import datetime, timedelta

from flask import (
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask.views import MethodView

from app.models.incidentmessagemodel import IncidentMessageModel
from app.models.reportmodel import ReportModel
from app.utils.auth_guards import login_required
from app.utils.incidents_data import IncidentsData

# In-memory typing state: {(incident_id, unit_name, sender_type): expiry}
_TYPING_STATE = {}

QUICK_REPLIES = [
    "I need urgent medical help",
    "I am trapped / unable to move",
    "Safe now, awaiting extraction",
    "Can you share your ETA?",
]


class IncidentsView(MethodView):
    """Render the incident queue with hazard reports."""

    decorators = [login_required]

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

    decorators = [login_required]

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


class ChatController:
    """JSON endpoints backing the floating responder chat widget."""

    @staticmethod
    def _ensure_assigned(incident_id, unit_name):
        incident = IncidentsData.get_incident(incident_id)
        if incident is None:
            abort(404)

        unit_names = [unit["name"] for unit in incident["units"]]
        if not unit_names or (unit_name and unit_name not in unit_names):
            abort(
                403,
                description="Chat is only available after a responder is assigned.",
            )
        return incident, unit_names

    @staticmethod
    def get_thread(incident_id):
        unit_name = request.args.get("unit", "").strip()
        viewer_role = request.args.get("viewer", "victim")
        incident, unit_names = ChatController._ensure_assigned(
            incident_id, unit_name
        )

        if not unit_name:
            unit_name = unit_names[0]

        IncidentMessageModel.mark_read(incident_id, unit_name, viewer_role)
        messages = IncidentMessageModel.get_for_unit(incident_id, unit_name)

        other_role = "responder" if viewer_role == "victim" else "victim"
        expiry = _TYPING_STATE.get((incident_id, unit_name, other_role))
        is_other_typing = bool(expiry and expiry > datetime.utcnow())

        return jsonify(
            {
                "incident_id": incident["id"],
                "incident_title": incident["title"],
                "unit": unit_name,
                "units": unit_names,
                "quick_replies": QUICK_REPLIES,
                "is_typing": is_other_typing,
                "messages": messages,
            }
        )

    @staticmethod
    def send_message(incident_id):
        data = request.get_json(silent=True) or request.form
        unit_name = (data.get("unit") or "").strip()
        sender_type = data.get("sender_type", "victim")
        message_type = data.get("message_type", "text")
        body = (data.get("message") or "").strip()
        latitude = data.get("latitude")
        longitude = data.get("longitude")

        incident, unit_names = ChatController._ensure_assigned(
            incident_id, unit_name
        )
        if not unit_name:
            unit_name = unit_names[0]

        if message_type == "location":
            if latitude is None or longitude is None:
                abort(
                    400,
                    description="Latitude and longitude are required for location sharing.",
                )
            latitude, longitude = float(latitude), float(longitude)
            if not body:
                body = f"Shared live location ({latitude:.5f}, {longitude:.5f})"
        elif not body:
            abort(400, description="Message body cannot be empty.")
        elif len(body) > IncidentMessageModel.MAX_MESSAGE_LENGTH:
            abort(400, description="Message is too long.")

        try:
            message = IncidentMessageModel.create(
                incident["id"],
                unit_name,
                body,
                sender_type=sender_type,
                message_type=message_type,
                latitude=latitude,
                longitude=longitude,
            )
        except ValueError as error:
            abort(400, description=str(error))

        _TYPING_STATE.pop((incident_id, unit_name, sender_type), None)

        return jsonify({"status": "ok", "message": message}), 201

    @staticmethod
    def set_typing(incident_id):
        data = request.get_json(silent=True) or {}
        unit_name = (data.get("unit") or "").strip()
        sender_type = data.get("sender_type", "victim")
        is_typing = bool(data.get("is_typing", True))

        incident, unit_names = ChatController._ensure_assigned(
            incident_id, unit_name
        )
        if not unit_name:
            unit_name = unit_names[0]

        key = (incident["id"], unit_name, sender_type)
        if is_typing:
            _TYPING_STATE[key] = datetime.utcnow() + timedelta(seconds=4)
        else:
            _TYPING_STATE.pop(key, None)

        return jsonify({"status": "ok"})
