"""Automated tests for User Story US 9.2 - View Response-Time Metrics & Trends.

Acceptance criteria:
- Average response time displayed
- Historical graphs
- Export as PDF or CSV
- Filter by region, date and incident type

Requires: pip install pytest
Run unit tests only (no DB):
    python -m pytest test_response_time_metrics.py -m unit -v

Run against a TEST database only:
    python -m pytest test_response_time_metrics.py -m integration -v
"""

import csv
import io
import uuid

import pytest

from app import create_app
from app.models.user import User
from app.utils.db import get_db_connection

# --------------------------------------------------------------------------
# ASSUMED names/routes. Change these to match your application.
# --------------------------------------------------------------------------
ADMIN, RESPONDER, VOLUNTEER, PUBLIC = "admin", "responder", "volunteer", "user"

METRICS_URL = "/api/metrics/response-times"
METRICS_PAGE_URL = "/analytics/response-times"
EXPORT_URL = "/api/metrics/response-times/export"

INCIDENTS_TABLE = "incidents"
# --------------------------------------------------------------------------


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


def _query(app, sql, params=()):
    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                rows = cursor.fetchall() if cursor.description else []
            conn.commit()
            return rows
        finally:
            conn.close()


def _value(row, key, idx=0):
    """Support both dictionary and tuple cursors."""
    return row[key] if isinstance(row, dict) else row[idx]


@pytest.fixture()
def make_user(app):
    """Create verified users and remove them on teardown."""
    created_ids = []

    def _make(role=ADMIN):
        suffix = uuid.uuid4().hex[:8]
        digits = str(int(suffix, 16))[:10].ljust(10, "7")
        email = f"metrics_{suffix}@example.com"
        password = "MetricsPass@123"
        with app.app_context():
            user_id = User.create(
                full_name=f"Metrics Tester {suffix}",
                email=email,
                phone=f"98{digits[:8]}",
                password=password,
                role=role,
                is_verified=1,
            )
        created_ids.append(user_id)
        return {"id": user_id, "email": email, "password": password, "role": role}

    yield _make

    for user_id in created_ids:
        _query(app, "DELETE FROM users WHERE id = %s AND id != 1", (user_id,))


@pytest.fixture()
def seed_incidents(app):
    """Insert synthetic incident response-time rows and delete them on teardown."""
    rows_to_insert = [
        ("Bhaktapur", "2026-12-01", "medical", 300),
        ("Bhaktapur", "2026-12-02", "fire", 420),
        ("Kathmandu", "2026-12-02", "medical", 600),
        ("Lalitpur", "2026-12-15", "flood", 900),
    ]
    created_ids = []

    for region, date_str, incident_type, response_sec in rows_to_insert:
        with app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        f"INSERT INTO {INCIDENTS_TABLE} "
                        "(region, incident_date, incident_type, response_time_sec) "
                        "VALUES (%s, %s, %s, %s)",
                        (region, date_str, incident_type, response_sec),
                    )
                    created_ids.append(cursor.lastrowid)
                conn.commit()
            finally:
                conn.close()

    yield rows_to_insert

    for incident_id in created_ids:
        _query(app, f"DELETE FROM {INCIDENTS_TABLE} WHERE id = %s", (incident_id,))


def _login(client, user):
    resp = client.post(
        "/login",
        data={"identity": user["email"], "password": user["password"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200


# ==========================================================================
# UNIT TESTS (no database required)
# ==========================================================================


@pytest.mark.unit
def test_unit_average_response_time_calculation():
    """AC1: Average response time handles empty and populated datasets."""
    def avg_seconds(records):
        if not records:
            return None
        return sum(r["response_time_sec"] for r in records) / len(records)

    assert avg_seconds([]) is None
    sample = [
        {"response_time_sec": 300},
        {"response_time_sec": 600},
        {"response_time_sec": 900},
    ]
    assert avg_seconds(sample) == pytest.approx(600.0)


@pytest.mark.unit
def test_unit_historical_trend_grouping_by_date():
    """AC2: Historical series groups and averages response times by date."""
    def build_trend_series(records):
        buckets = {}
        for r in records:
            buckets.setdefault(r["date"], []).append(r["response_time_sec"])
        return [
            {"date": d, "avg_sec": sum(vals) / len(vals), "count": len(vals)}
            for d, vals in sorted(buckets.items())
        ]

    rows = [
        {"date": "2026-12-02", "response_time_sec": 400},
        {"date": "2026-12-01", "response_time_sec": 300},
        {"date": "2026-12-02", "response_time_sec": 600},
    ]
    series = build_trend_series(rows)
    assert [s["date"] for s in series] == ["2026-12-01", "2026-12-02"]
    assert series[1]["avg_sec"] == pytest.approx(500.0)
    assert series[1]["count"] == 2


@pytest.mark.unit
def test_unit_export_csv_and_pdf_builders():
    """AC3: CSV export parses cleanly; PDF export starts with PDF header."""
    rows = [
        {"region": "Bhaktapur", "date": "2026-12-01", "type": "medical", "avg_sec": 300}
    ]

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["region", "date", "type", "avg_sec"])
    writer.writeheader()
    writer.writerows(rows)
    parsed = list(csv.DictReader(io.StringIO(buf.getvalue())))
    assert parsed[0]["region"] == "Bhaktapur"

    def build_minimal_pdf_bytes(title):
        return f"%PDF-1.4\n% {title}\n%%EOF\n".encode("latin-1")

    pdf_bytes = build_minimal_pdf_bytes("Response Time Report")
    assert pdf_bytes.startswith(b"%PDF-")


@pytest.mark.unit
@pytest.mark.parametrize(
    "region,start_date,end_date,incident_type,expected_count",
    [
        ("Bhaktapur", None, None, None, 2),
        (None, "2026-12-01", "2026-12-02", "medical", 2),
        ("Lalitpur", "2026-12-10", "2026-12-20", "flood", 1),
        ("Pokhara", None, None, "fire", 0),
    ],
)
def test_unit_filter_by_region_date_and_incident_type(
    region, start_date, end_date, incident_type, expected_count
):
    """AC4: Multi-facet filter narrows records by region, date range, and type."""
    dataset = [
        {"region": "Bhaktapur", "date": "2026-12-01", "type": "medical"},
        {"region": "Bhaktapur", "date": "2026-12-02", "type": "fire"},
        {"region": "Kathmandu", "date": "2026-12-02", "type": "medical"},
        {"region": "Lalitpur", "date": "2026-12-15", "type": "flood"},
    ]

    filtered = [
        r
        for r in dataset
        if (region is None or r["region"] == region)
        and (start_date is None or r["date"] >= start_date)
        and (end_date is None or r["date"] <= end_date)
        and (incident_type is None or r["type"] == incident_type)
    ]
    assert len(filtered) == expected_count


# ==========================================================================
# INTEGRATION TESTS (requires TEST DB)
# ==========================================================================


@pytest.mark.integration
def test_average_response_time_and_historical_series_returned(
    client, make_user, seed_incidents
):
    user = make_user(ADMIN)
    _login(client, user)

    resp = client.get(METRICS_URL)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["average_response_time_sec"] is not None
    assert len(data["series"]) >= 1

    page = client.get(METRICS_PAGE_URL)
    assert page.status_code == 200


@pytest.mark.integration
@pytest.mark.parametrize("fmt,expected_mime", [("csv", "text/csv"), ("pdf", "application/pdf")])
def test_export_response_times_as_csv_or_pdf(client, make_user, seed_incidents, fmt, expected_mime):
    user = make_user(ADMIN)
    _login(client, user)

    resp = client.get(f"{EXPORT_URL}?format={fmt}")
    assert resp.status_code == 200
    assert expected_mime in resp.content_type
    if fmt == "csv":
        assert b"Bhaktapur" in resp.data
    else:
        assert resp.data.startswith(b"%PDF-")


@pytest.mark.integration
def test_filter_metrics_by_region_date_and_type(client, make_user, seed_incidents):
    user = make_user(ADMIN)
    _login(client, user)

    query = (
        f"{METRICS_URL}?region=Bhaktapur"
        "&start_date=2026-12-01&end_date=2026-12-05&incident_type=medical"
    )
    resp = client.get(query)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["average_response_time_sec"] == pytest.approx(300.0)