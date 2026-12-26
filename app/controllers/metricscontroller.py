"""Admin response-time metrics controllers (/admin/metrics)."""

import csv
import io
from datetime import date, timedelta
from urllib.parse import urlencode

from flask import Response, abort, jsonify, render_template, request
from flask.views import MethodView

from app.models.incident_type import IncidentType
from app.models.region import Region
from app.models.Responsetimemetric import (
    ResponseTimeMetric,
    format_duration,
    parse_date,
)
from app.utils.auth_guards import admin_required


DEFAULT_WINDOW_DAYS = 29


def _filters():
    """Read the list filters from the query string."""
    end = parse_date(request.args.get("end")) or date.today()
    start = parse_date(request.args.get("start")) or (
        end - timedelta(days=DEFAULT_WINDOW_DAYS)
    )
    if start > end:
        start, end = end, start
    return {
        "start": start,
        "end": end,
        "region_id": request.args.get("region_id") or None,
        "incident_type_id": request.args.get("type_id") or None,
    }


def _group():
    group = (request.args.get("group") or "day").strip().lower()
    return group if group in ("day", "week", "month") else "day"


class MetricsView(MethodView):
    """Render the response-time dashboard."""

    decorators = [admin_required]

    def get(self):
        filters = _filters()
        group = _group()
        summary = ResponseTimeMetric.summarize(group=group, **filters)
        export_args = {
            "start": filters["start"].isoformat(),
            "end": filters["end"].isoformat(),
            "group": group,
        }
        if filters["region_id"]:
            export_args["region_id"] = filters["region_id"]
        if filters["incident_type_id"]:
            export_args["type_id"] = filters["incident_type_id"]

        return render_template(
            "Responsetimemetric.html",
            active_nav="metrics",
            filters=filters,
            group=group,
            summary=summary,
            export_query=urlencode(export_args),
            regions=Region.all_by_name(),
            types=IncidentType.all_by_name(),
        )


class MetricsSummaryView(MethodView):
    """Return the average response time and trend as JSON."""

    decorators = [admin_required]

    def get(self):
        return jsonify(ResponseTimeMetric.summarize(group=_group(), **_filters()))


class MetricsExportView(MethodView):
    """Download the filtered response-time rows as CSV or PDF."""

    decorators = [admin_required]

    def get(self):
        filters = _filters()
        export_format = (request.args.get("format") or "csv").strip().lower()
        rows = ResponseTimeMetric.filtered(**filters)
        if not rows:
            abort(404, "Nothing to export")

        if export_format == "pdf":
            body = _to_pdf(rows, filters)
            mimetype = "application/pdf"
        else:
            body = _to_csv(rows)
            mimetype = "text/csv"

        filename = f"response-times.{export_format}"
        return Response(
            body,
            mimetype=mimetype,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


def _row_values(row):
    return [
        row.reported_at.strftime("%Y-%m-%d %H:%M") if row.reported_at else "",
        row.responded_at.strftime("%Y-%m-%d %H:%M") if row.responded_at else "",
        row.region.name if row.region else "",
        row.incident_type.name if row.incident_type else "",
        format_duration(row.response_seconds),
    ]


HEADERS = ("Reported at", "Responded at", "Region", "Incident type", "Response time")


def _to_csv(rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(HEADERS)
    for row in rows:
        writer.writerow(_row_values(row))
    return buffer.getvalue()


def _to_pdf(rows, filters):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()

    title = Paragraph(
        f"Response times {filters['start']} to {filters['end']}",
        styles["Title"],
    )
    summary = ResponseTimeMetric.summarize(**filters)
    note = Paragraph(
        f"{summary['count']} incidents, average {summary['average_display']}",
        styles["Normal"],
    )

    data = [list(HEADERS)]
    for row in rows:
        data.append(_row_values(row))

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]
        )
    )

    document.build([title, note, Spacer(1, 12), table])
    return buffer.getvalue()
