"""Admin-only response-time metrics controllers (/admin/metrics)."""

import csv
import io
from datetime import date
from functools import wraps

from flask import Response, jsonify, render_template, request
from flask.views import MethodView

from app.models.Responsetimemetric import ResponseTimeMetric, parse_date
from app.models.incident_type import IncidentType
from app.models.region import Region
from app.utils.auth_guards import _load_verified_session_user, admin_required


def metrics_api_required(view_func):
    """Require the predefined admin account and return JSON errors."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user, role = _load_verified_session_user()
        if not user:
            return jsonify({"error": "Admin authentication required."}), 401
        if role != "admin":
            return jsonify({"error": "Administrator access required."}), 403
        return view_func(*args, **kwargs)

    return wrapped


def _to_int(value):
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _filters_from_request():
    """Read and validate the shared filter query parameters."""
    start_raw = (request.args.get("start") or "").strip()
    end_raw = (request.args.get("end") or "").strip()
    start = parse_date(start_raw)
    end = parse_date(end_raw)

    # Ignore a reversed date range instead of returning confusing results.
    if start and end and start > end:
        start, end = end, start

    group = (request.args.get("group") or "day").strip().lower()
    if group not in ("day", "week", "month"):
        group = "day"

    type_id = _to_int(request.args.get("type_id") or request.args.get("incident_type_id"))

    return {
        "start_raw": start_raw,
        "end_raw": end_raw,
        "start": start,
        "end": end,
        "region_id": _to_int(request.args.get("region_id")),
        "incident_type_id": type_id,
        "group": group,
    }


def _summary_for(filters):
    return ResponseTimeMetric.summarize(
        start=filters["start"],
        end=filters["end"],
        region_id=filters["region_id"],
        incident_type_id=filters["incident_type_id"],
        group=filters["group"],
    )


def _default_range():
    today = date.today()
    return today.replace(day=1), today


class MetricsView(MethodView):
    """Render the admin response-time metrics dashboard."""

    decorators = [admin_required]

    def get(self):
        filters = _filters_from_request()
        if not filters["start_raw"] and not filters["end_raw"]:
            start, end = _default_range()
            filters["start"] = start
            filters["end"] = end

        regions = Region.all_by_name()
        types = IncidentType.all_by_name()

        return render_template(
            "Responsetimemetric.html",
            active_nav="metrics",
            filters={
                "start": filters["start"].isoformat() if filters["start"] else "",
                "end": filters["end"].isoformat() if filters["end"] else "",
                "region_id": filters["region_id"],
                "type_id": filters["incident_type_id"],
                "group": filters["group"],
            },
            regions=regions,
            types=types,
            incident_types=types,
        )


class MetricsSummaryView(MethodView):
    """Return the average response time and trend as JSON."""

    decorators = [metrics_api_required]

    def get(self):
        filters = _filters_from_request()
        summary = _summary_for(filters)
        summary["filters"] = {
            "start": filters["start"].isoformat() if filters["start"] else None,
            "end": filters["end"].isoformat() if filters["end"] else None,
            "region_id": filters["region_id"],
            "type_id": filters["incident_type_id"],
            "group": filters["group"],
        }
        return jsonify(summary)


class MetricsExportView(MethodView):
    """Export the response-time summary as CSV or PDF."""

    decorators = [admin_required]

    def get(self):
        fmt = (request.args.get("format") or "csv").strip().lower()
        filters = _filters_from_request()
        summary = _summary_for(filters)

        if fmt == "pdf":
            return self._pdf(summary, filters)
        return self._csv(summary, filters)

    @staticmethod
    def _csv(summary, filters):
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["Response time metrics"])
        writer.writerow(
            [
                "From",
                filters["start"].isoformat() if filters["start"] else "",
                "To",
                filters["end"].isoformat() if filters["end"] else "",
            ]
        )
        writer.writerow(["Incident type", filters["incident_type_id"] or "All"])
        writer.writerow(["Region", filters["region_id"] or "All"])
        writer.writerow(["Group by", filters["group"]])
        writer.writerow([])
        writer.writerow(["Incidents", summary["count"]])
        writer.writerow(
            [
                "Average response time (mm:ss)",
                summary["average_display"],
            ]
        )
        writer.writerow(
            ["Average response time (seconds)", summary["average_seconds"] or 0]
        )
        writer.writerow([])
        writer.writerow(
            ["Period", "Incidents", "Average (mm:ss)", "Average (seconds)"]
        )
        for item in summary["trend"]:
            writer.writerow(
                [
                    item["period"],
                    item["count"],
                    item["average_display"],
                    item["average_seconds"],
                ]
            )

        return Response(
            buffer.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=response_time_metrics.csv"
            },
        )

    @staticmethod
    def _pdf(summary, filters):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )
        styles = getSampleStyleSheet()
        flow = [
            Paragraph("Response time metrics", styles["Title"]),
            Spacer(1, 0.4 * cm),
            Paragraph(
                "From: {start} &nbsp;&nbsp; To: {end}".format(
                    start=filters["start"].isoformat() if filters["start"] else "All",
                    end=filters["end"].isoformat() if filters["end"] else "All",
                ),
                styles["Normal"],
            ),
            Paragraph(
                "Region ID: {region} &nbsp;&nbsp; Incident type ID: {type_id} "
                "&nbsp;&nbsp; Group by: {group}".format(
                    region=filters["region_id"] or "All",
                    type_id=filters["incident_type_id"] or "All",
                    group=filters["group"],
                ),
                styles["Normal"],
            ),
            Spacer(1, 0.5 * cm),
            Paragraph(
                "Total incidents: {count} &nbsp;&nbsp; "
                "Average response time: {avg}".format(
                    count=summary["count"],
                    avg=summary["average_display"],
                ),
                styles["Heading2"],
            ),
            Spacer(1, 0.5 * cm),
        ]

        table_data = [["Period", "Incidents", "Average (mm:ss)", "Average (seconds)"]]
        for item in summary["trend"]:
            table_data.append(
                [
                    item["period"],
                    str(item["count"]),
                    item["average_display"],
                    str(item["average_seconds"]),
                ]
            )
        if len(table_data) == 1:
            table_data.append(["No data", "0", "--:--", "0"])

        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b5c")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f7")]),
                ]
            )
        )
        flow.append(table)
        doc.build(flow)

        return Response(
            buffer.getvalue(),
            mimetype="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=response_time_metrics.pdf"
            },
        )
