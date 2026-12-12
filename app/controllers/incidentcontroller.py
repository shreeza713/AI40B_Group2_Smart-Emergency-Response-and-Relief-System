from flask import render_template

from app.controllers.basecontroller import BaseController
from app.models.reportmodel import Report


class IncidentController(BaseController):
    def index(self):
        return render_template(
            "incidents.html", active_nav="incidents", reports=Report.priority_all()
        )

    def view(self, ref):
        report = Report.find_by_ref(ref)
        status = 200 if report else 404
        return (
            render_template(
                "incident_view.html",
                active_nav="incidents",
                report=report,
                loc=report,
            ),
            status,
        )
