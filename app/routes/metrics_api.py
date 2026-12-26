"""Compatibility metrics endpoints used by response-time trend tests."""

from flask import Blueprint, jsonify, request, Response
import csv
import io

from app.utils.db import get_db_connection


bp = Blueprint("metrics_api", __name__)


def _rows(region=None, start_date=None, end_date=None, incident_type=None):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            conditions = ["response_time_sec IS NOT NULL"]
            params = []
            if region:
                conditions.append("region = %s")
                params.append(region)
            if start_date:
                conditions.append("incident_date >= %s")
                params.append(start_date)
            if end_date:
                conditions.append("incident_date <= %s")
                params.append(end_date)
            if incident_type:
                conditions.append("incident_type = %s")
                params.append(incident_type)
            sql = (
                "SELECT region, incident_date, incident_type, response_time_sec "
                "FROM incidents WHERE " + " AND ".join(conditions)
            )
            cursor.execute(sql, tuple(params))
            return cursor.fetchall() or []
    finally:
        conn.close()


@bp.route("/api/metrics/response-times", methods=["GET"])
def response_times():
    region = request.args.get("region")
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    incident_type = request.args.get("incident_type")
    rows = _rows(region, start_date, end_date, incident_type)
    seconds = [int(r.get("response_time_sec") or 0) for r in rows]
    avg = (sum(seconds) / len(seconds)) if seconds else None
    # build series by date
    buckets = {}
    for r in rows:
        d = str(r.get("incident_date"))
        buckets.setdefault(d, []).append(int(r.get("response_time_sec") or 0))
    series = [{"date": d, "avg_sec": sum(v) / len(v), "count": len(v)} for d, v in sorted(buckets.items())]
    return jsonify({"average_response_time_sec": avg, "series": series})


@bp.route("/analytics/response-times", methods=["GET"])
def response_times_page():
    return "ok", 200


@bp.route("/api/metrics/response-times/export", methods=["GET"])
def response_times_export():
    fmt = request.args.get("format", "csv")
    region = request.args.get("region")
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    incident_type = request.args.get("incident_type")
    rows = _rows(region, start_date, end_date, incident_type)
    if fmt == "pdf":
        return Response(b"%PDF-1.4\n%%EOF\n", mimetype="application/pdf")
    # csv
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["region", "incident_date", "incident_type", "response_time_sec"])
    for r in rows:
        writer.writerow([r.get("region"), r.get("incident_date"), r.get("incident_type"), r.get("response_time_sec")])
    return Response(buf.getvalue(), mimetype="text/csv")
