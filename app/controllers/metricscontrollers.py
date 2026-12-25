import csv
import io
import sqlite3
from contextlib import closing
from datetime import date, timedelta

from flask import Response, abort, current_app, jsonify, render_template, request
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

from app.controllers.basecontroller import BaseController
from app.models.metricsmodel import MetricsModel


class MetricsController(BaseController):
    allowed_roles = ("admin", "manager")

    def connect(self):
        # Replace with your Database class if you prefer.
        return closing(sqlite3.connect(current_app.config["DATABASE"]))

    def filters(self):
        try:
            end = date.fromisoformat(request.args.get("end") or date.today().isoformat())
            start = date.fromisoformat(request.args.get("start") or (end - timedelta(days=29)).isoformat())
        except ValueError:
            abort(400, "Dates must be YYYY-MM-DD")
        if start > end:
            abort(400, "Start date is after end date")
        return start, end, request.args.get("region"), request.args.get("incident_type")

    def index(self):
        self.authorise()
        start, end, *_ = self.filters()
        with self.connect() as conn:
            model = MetricsModel(conn)
            return render_template("metrics.html", start=start, end=end,
                                   regions=model.options("region"),
                                   types=model.options("incident_type"))

    def data(self):
        self.authorise()
        with self.connect() as conn:
            rows = MetricsModel(conn).fetch(*self.filters())
        return jsonify(MetricsModel.summarise(rows, request.args.get("group", "day")))

    def export(self, fmt):
        self.authorise()
        filters = self.filters()
        with self.connect() as conn:
            rows = MetricsModel(conn).fetch(*filters)
        if not rows or fmt not in ("csv", "pdf"):
            abort(404, "Nothing to export")
        body = self.to_csv(rows) if fmt == "csv" else self.to_pdf(rows, filters)
        return Response(body, mimetype="text/csv" if fmt == "csv" else "application/pdf",
                        headers={"Content-Disposition": f"attachment; filename=response-times.{fmt}"})

    def to_csv(self, rows):
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            # Stop spreadsheets running text as formulas.
            writer.writerow({k: f"'{v}" if str(v).startswith(("=", "+", "-", "@")) else v
                             for k, v in row.items()})
        return out.getvalue()

    def to_pdf(self, rows, filters):
        start, end, region, kind = filters
        summary = MetricsModel.summarise(rows, request.args.get("group", "day"))
        minutes, seconds = divmod(summary["average_seconds"], 60)
        style = getSampleStyleSheet()
        chart = HorizontalLineChart()
        chart.x, chart.y, chart.width, chart.height = 30, 30, 400, 160
        chart.data = [[p["seconds"] / 60 for p in summary["trend"]]]
        step = max(1, len(summary["trend"]) // 8)
        chart.categoryAxis.categoryNames = [
            p["period"][5:] if i % step == 0 else "" for i, p in enumerate(summary["trend"])]
        chart.valueAxis.valueMin = 0
        drawing = Drawing(450, 210)
        drawing.add(chart)
        lines = [f"Period: {start} to {end}", f"Region: {region or 'All'}",
                 f"Incident type: {kind or 'All'}", f"Incidents: {len(rows)}",
                 f"Average response time: {minutes}m {seconds}s",
                 f"Generated: {date.today()}", "Graph: average minutes"]
        buffer = io.BytesIO()
        SimpleDocTemplate(buffer).build(
            [Paragraph("Response-time report", style["Title"])]
            + [Paragraph(x.replace("&", "&amp;").replace("<", "&lt;"), style["Normal"]) for x in lines]
            + [drawing])
        return buffer.getvalue()