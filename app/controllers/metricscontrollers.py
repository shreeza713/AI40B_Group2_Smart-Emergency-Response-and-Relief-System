"""Admin-only response-time metrics controllers using raw MySQL."""

import csv
import io
from datetime import date
from functools import wraps

from flask import Response, current_app, jsonify, render_template, request
from flask.views import MethodView

from app.models.Responsetimemetric import ResponseTimeMetric, parse_date
from app.models.incident_type import IncidentType
from app.models.region import Region
from app.utils.auth_guards import (
    _load_verified_session_user,
    admin_required,
)


def metrics_api_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        try:
            user, role = _load_verified_session_user()
        except Exception:
            return jsonify({"error": "Could not verify the admin session."}), 503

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
    start_raw = (request.args.get("start") or "").strip()
    end_raw = (request.args.get("end") or "").strip()
    start = parse_date(start_raw)
    end = parse_date(end_raw)
    errors = []

    if start_raw and start is None:
        errors.append("Start date must use YYYY-MM-DD.")
    if end_raw and end is None:
        errors.append("End date must use YYYY-MM-DD.")

    if start and end and start > end:
        start, end = end, start

    group = (request.args.get("group") or "day").strip().lower()
    if group not in ("day", "week", "month"):
        group = "day"

    raw_region = (request.args.get("region_id") or "").strip()
    region_id = _to_int(raw_region)
    if raw_region and region_id is None:
        errors.append("Region filter is invalid.")

    raw_type = (
        request.args.get("type_id")
        or request.args.get("incident_type_id")
        or ""
    ).strip()
    type_id = _to_int(raw_type)
    if raw_type and type_id is None:
        errors.append("Incident type filter is invalid.")

    return {
        "start_raw": start_raw,
        "end_raw": end_raw,
        "start": start,
        "end": end,
        "region_id": region_id,
        "incident_type_id": type_id,
        "group": group,
        "errors": errors,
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


def _filters_payload(filters):
    return {
        "start": filters["start"].isoformat() if filters["start"] else None,
        "end": filters["end"].isoformat() if filters["end"] else None,
        "region_id": filters["region_id"],
        "type_id": filters["incident_type_id"],
        "group": filters["group"],
    }


def _lookup_name(rows, target_id):
    if not target_id:
        return "All"
    for row in rows:
        if _to_int(row.get("id")) == target_id:
            return row.get("name") or "All"
    return "All"


def _format_datetime(value):
    if not value:
        return ""
    return value.strftime("%Y-%m-%d %H:%M:%S")


def _csv_safe(value):
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


class MetricsView(MethodView):
    decorators = [admin_required]

    def get(self):
        filters = _filters_from_request()
        if (
            not filters["start_raw"]
            and not filters["end_raw"]
            and not filters["errors"]
        ):
            start, end = _default_range()
            filters["start"] = start
            filters["end"] = end

        regions = []
        types = []
        load_error = None
        try:
            regions = Region.all_by_name()
            types = IncidentType.all_by_name()
        except Exception:
            current_app.logger.exception("Failed to load metrics filter options")
            load_error = "Response time filters could not be loaded from MySQL."

        summary = ResponseTimeMetric.empty_summary(filters["group"])
        if not filters["errors"]:
            try:
                summary = _summary_for(filters)
            except Exception:
                current_app.logger.exception("Failed to load response time metrics")
                load_error = "Response time metrics could not be loaded from MySQL."

        return render_template(
            "Responsetimemetric.html",
            active_nav="metrics",
            filters={
                "start": filters["start"].isoformat() if filters["start"] else "",
                "end": filters["end"].isoformat() if filters["end"] else "",
                "region_id": filters["region_id"] or "",
                "type_id": filters["incident_type_id"] or "",
                "group": filters["group"],
            },
            filter_errors=filters["errors"],
            load_error=load_error,
            summary=summary,
            regions=regions,
            types=types,
            incident_types=types,
        )


class MetricsSummaryView(MethodView):
    decorators = [metrics_api_required]

    def get(self):
        filters = _filters_from_request()
        if filters["errors"]:
            return (
                jsonify(
                    {
                        "error": " ".join(filters["errors"]),
                        "errors": filters["errors"],
                    }
                ),
                400,
            )

        try:
            summary = _summary_for(filters)
        except Exception:
            current_app.logger.exception("Failed to summarize response time metrics")
            return (
                jsonify({"error": "Could not load response time metrics."}),
                503,
            )

        summary["filters"] = _filters_payload(filters)
        return jsonify(summary)


class MetricsExportView(MethodView):
    decorators = [admin_required]

    def get(self):
        fmt = (request.args.get("format") or "csv").strip().lower()
        if fmt not in ("csv", "pdf"):
            return Response(
                "Unsupported export format. Use csv or pdf.",
                status=400,
                mimetype="text/plain",
            )

        filters = _filters_from_request()
        if filters["errors"]:
            return Response(
                " ".join(filters["errors"]),
                status=400,
                mimetype="text/plain",
            )

        try:
            summary = _summary_for(filters)
            details = ResponseTimeMetric.list_detailed(
                start=filters["start"],
                end=filters["end"],
                region_id=filters["region_id"],
                incident_type_id=filters["incident_type_id"],
            )
            region_name = _lookup_name(
                Region.all_by_name(),
                filters["region_id"],
            )
            type_name = _lookup_name(
                IncidentType.all_by_name(),
                filters["incident_type_id"],
            )
        except Exception:
            current_app.logger.exception("Failed to export response time metrics")
            return Response(
                "Could not export response time metrics.",
                status=503,
                mimetype="text/plain",
            )

        if fmt == "pdf":
            return self._pdf(
                summary,
                filters,
                details,
                region_name,
                type_name,
            )
        return self._csv(
            summary,
            filters,
            details,
            region_name,
            type_name,
        )

    @staticmethod
    def _csv(summary, filters, details, region_name, type_name):
        buffer = io.StringIO()
        writer = csv.writer(buffer)

        writer.writerow(["Response time metrics"])
        writer.writerow(["Generated at", summary["generated_at"]])
        writer.writerow(
            [
                "From",
                filters["start"].isoformat() if filters["start"] else "All",
                "To",
                filters["end"].isoformat() if filters["end"] else "All",
            ]
        )
        writer.writerow(["Region", region_name])
        writer.writerow(["Incident type", type_name])
        writer.writerow(["Group by", filters["group"]])
        writer.writerow([])

        writer.writerow(["Summary"])
        writer.writerow(["Total incidents", summary["count"]])
        writer.writerow(
            ["Average response time (mm:ss)", summary["average_display"]]
        )
        writer.writerow(
            [
                "Average response time (seconds)",
                summary["average_seconds"]
                if summary["average_seconds"] is not None
                else "",
            ]
        )
        writer.writerow(["Fastest response (mm:ss)", summary["fastest_display"]])
        writer.writerow(["Slowest response (mm:ss)", summary["slowest_display"]])
        writer.writerow(["Median response (mm:ss)", summary["median_display"]])
        writer.writerow(["90th percentile (mm:ss)", summary["p90_display"]])
        writer.writerow([])

        writer.writerow(["Trend"])
        writer.writerow(
            ["Period", "Incidents", "Average (mm:ss)", "Average (seconds)"]
        )
        if summary["trend"]:
            for item in summary["trend"]:
                writer.writerow(
                    [
                        item["period"],
                        item["count"],
                        item["average_display"],
                        item["average_seconds"],
                    ]
                )
        else:
            writer.writerow(["No data", "", "", ""])
        writer.writerow([])

        writer.writerow(["By region"])
        writer.writerow(
            [
                "Region",
                "Incidents",
                "Average (mm:ss)",
                "Average (seconds)",
                "Share (%)",
            ]
        )
        if summary["by_region"]:
            for item in summary["by_region"]:
                writer.writerow(
                    [
                        _csv_safe(item["name"]),
                        item["count"],
                        item["average_display"],
                        item["average_seconds"],
                        item["share"],
                    ]
                )
        else:
            writer.writerow(["No data", "", "", "", ""])
        writer.writerow([])

        writer.writerow(["By incident type"])
        writer.writerow(
            [
                "Incident type",
                "Incidents",
                "Average (mm:ss)",
                "Average (seconds)",
                "Share (%)",
            ]
        )
        if summary["by_incident_type"]:
            for item in summary["by_incident_type"]:
                writer.writerow(
                    [
                        _csv_safe(item["name"]),
                        item["count"],
                        item["average_display"],
                        item["average_seconds"],
                        item["share"],
                    ]
                )
        else:
            writer.writerow(["No data", "", "", "", ""])
        writer.writerow([])

        writer.writerow(["Incident details"])
        writer.writerow(
            [
                "Reported at",
                "Responded at",
                "Region",
                "Incident type",
                "Response (mm:ss)",
                "Response (seconds)",
            ]
        )
        if details:
            for row in details:
                writer.writerow(
                    [
                        _format_datetime(row.get("reported_at")),
                        _format_datetime(row.get("responded_at")),
                        _csv_safe(row.get("region_name")),
                        _csv_safe(row.get("incident_type_name")),
                        row.get("response_display") or "--:--",
                        row.get("response_seconds")
                        if row.get("response_seconds") is not None
                        else "",
                    ]
                )
        else:
            writer.writerow(["No incidents match these filters.", "", "", "", "", ""])

        return Response(
            buffer.getvalue().encode("utf-8-sig"),
            mimetype="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=response_time_metrics.csv"
            },
        )

    @staticmethod
    def _pdf(summary, filters, details, region_name, type_name):
        try:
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
        except ImportError:
            return Response(
                "PDF export needs the reportlab package.",
                status=503,
                mimetype="text/plain",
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
            Spacer(1, 0.3 * cm),
            Paragraph(
                "Generated at: {generated}".format(
                    generated=summary["generated_at"]
                ),
                styles["Normal"],
            ),
            Paragraph(
                "From: {start} &nbsp;&nbsp; To: {end}".format(
                    start=filters["start"].isoformat() if filters["start"] else "All",
                    end=filters["end"].isoformat() if filters["end"] else "All",
                ),
                styles["Normal"],
            ),
            Paragraph(
                "Region: {region} &nbsp;&nbsp; Incident type: {type_name} "
                "&nbsp;&nbsp; Group by: {group}".format(
                    region=region_name,
                    type_name=type_name,
                    group=filters["group"],
                ),
                styles["Normal"],
            ),
            Spacer(1, 0.45 * cm),
        ]

        summary_data = [
            ["Total incidents", str(summary["count"])],
            ["Average response time", summary["average_display"]],
            ["Fastest response", summary["fastest_display"]],
            ["Slowest response", summary["slowest_display"]],
            ["Median response", summary["median_display"]],
            ["90th percentile", summary["p90_display"]],
        ]
        summary_table = Table(summary_data, colWidths=[6.5 * cm, 6.5 * cm])
        summary_table.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2f7")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        flow.extend([summary_table, Spacer(1, 0.5 * cm)])

        def add_section(title, header, rows, empty_row):
            flow.append(Paragraph(title, styles["Heading2"]))
            table_data = [header]
            if rows:
                table_data.extend(rows)
            else:
                table_data.append(empty_row)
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
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#eef2f7")],
                        ),
                    ]
                )
            )
            flow.extend([table, Spacer(1, 0.45 * cm)])

        add_section(
            "Trend",
            ["Period", "Incidents", "Average (mm:ss)", "Average (seconds)"],
            [
                [
                    item["period"],
                    str(item["count"]),
                    item["average_display"],
                    str(item["average_seconds"]),
                ]
                for item in summary["trend"]
            ],
            ["No data", "0", "--:--", "0"],
        )
        add_section(
            "By region",
            ["Region", "Incidents", "Average (mm:ss)", "Share (%)"],
            [
                [
                    item["name"],
                    str(item["count"]),
                    item["average_display"],
                    str(item["share"]),
                ]
                for item in summary["by_region"]
            ],
            ["No data", "0", "--:--", "0"],
        )
        add_section(
            "By incident type",
            ["Incident type", "Incidents", "Average (mm:ss)", "Share (%)"],
            [
                [
                    item["name"],
                    str(item["count"]),
                    item["average_display"],
                    str(item["share"]),
                ]
                for item in summary["by_incident_type"]
            ],
            ["No data", "0", "--:--", "0"],
        )

        detail_rows = []
        for row in details[:25]:
            detail_rows.append(
                [
                    _format_datetime(row.get("reported_at")),
                    _format_datetime(row.get("responded_at")),
                    row.get("region_name") or "",
                    row.get("incident_type_name") or "",
                    row.get("response_display") or "--:--",
                ]
            )
        add_section(
            "Recent incidents",
            [
                "Reported at",
                "Responded at",
                "Region",
                "Incident type",
                "Response (mm:ss)",
            ],
            detail_rows,
            ["No incidents match these filters.", "", "", "", ""],
        )
        if len(details) > 25:
            flow.append(
                Paragraph(
                    "Showing the latest 25 of {total} matching records. "
                    "Use CSV export for the full list.".format(total=len(details)),
                    styles["Normal"],
                )
            )

        doc.build(flow)
        return Response(
            buffer.getvalue(),
            mimetype="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=response_time_metrics.pdf"
            },
        )
