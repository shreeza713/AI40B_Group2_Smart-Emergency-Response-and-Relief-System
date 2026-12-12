"""Incident queue and detail controllers (/incidents)."""

from flask import abort, render_template
from flask.views import MethodView

from app.models.reportmodel import ReportModel
from app.utils.auth_guards import login_required
from app.utils.incidents_data import IncidentsData


class IncidentsView(MethodView):
    """Render the incident queue with hazard reports."""

    decorators = [login_required]

    def get(self):
        hazards = ReportModel.hazard_reports()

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
            incidents=IncidentsData.get_incidents(),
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

        return render_template(
            "incident_detail.html",
            active_nav="incidents",
            incident=incident,
            elapsed=elapsed,
            elapsed_label=IncidentsData.format_elapsed(elapsed),
            reported_ago=IncidentsData.get_reported_ago(),
        )
