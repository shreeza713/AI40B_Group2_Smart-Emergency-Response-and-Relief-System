"""Automated tests for Submit a Structured Emergency Report."""

import re
import uuid

import pymysql
import pytest

from app import create_app
from app.models.emergency_report import EmergencyReport
from app.models.user import User
from app.utils.db import get_db_connection


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def test_user_and_cleanup(app):
    """Create a verified test user and clean up its reports + user row on teardown."""
    created_emails = []

    def _create_verified_user():
        suffix = uuid.uuid4().hex[:8]
        digits = str(int(suffix, 16))[:10].ljust(10, "3")
        email = f"rep_{suffix}@example.com"
        phone = f"97{digits[:8]}"
        password = "ReportPass@123"
        with app.app_context():
            user_id = User.create(
                full_name=f"Reporter {suffix}",
                email=email,
                phone=phone,
                password=password,
                role="user",
                is_verified=1,
            )
        created_emails.append(email)
        return {
            "id": user_id,
            "email": email,
            "phone": phone,
            "password": password,
        }

    yield _create_verified_user

    if created_emails:
        with app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    for email in created_emails:
                        cursor.execute(
                            "DELETE FROM users WHERE LOWER(TRIM(email)) = %s AND id != 1",
                            (email.lower(),),
                        )
                conn.commit()
            finally:
                conn.close()


def _login_user(client, email, password):
    resp = client.post(
        "/login",
        data={"identity": email, "password": password},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Emergency Operations Overview" in resp.data


def test_emergency_report_requires_authentication(client):
    assert client.get("/report/emergency").headers["Location"].endswith("/login")
    assert (
        client.post("/report/emergency/submit", data={}).headers["Location"].endswith("/login")
    )
    assert (
        client.get("/report/emergency/confirmation/RSP-2026-TEST0001")
        .headers["Location"]
        .endswith("/login")
    )


def test_structured_form_fields_present(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user["email"], user["password"])

    for route in ("/report/emergency", "/report"):
        resp = client.get(route)
        assert resp.status_code == 200
        for etype in EmergencyReport.EMERGENCY_TYPES:
            assert etype.encode() in resp.data
        for sev in EmergencyReport.SEVERITY_LEVELS:
            assert sev.encode() in resp.data
        assert b"Detect GPS Location" in resp.data
        assert b'name="latitude"' in resp.data
        assert b'name="longitude"' in resp.data
        assert b'name="description"' in resp.data


def test_validation_missing_fields_and_invalid_coordinates(
    app, client, test_user_and_cleanup
):
    user = test_user_and_cleanup()
    _login_user(client, user["email"], user["password"])

    # Missing required fields / too short description
    resp_short = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Fire",
            "severity": "High",
            "description": "Too short",
            "location": "New Road, Kathmandu",
        },
    )
    assert resp_short.status_code == 400
    assert b"at least 15 characters" in resp_short.data

    resp_missing_loc = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Fire",
            "severity": "High",
            "description": "Large electrical fire inside ground floor shop.",
            "location": "",
        },
    )
    assert resp_missing_loc.status_code == 400
    assert b"enter the emergency location" in resp_missing_loc.data

    # Invalid coordinates: only latitude without longitude
    resp_half_coords = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Fire",
            "severity": "High",
            "description": "Large electrical fire inside ground floor shop.",
            "location": "New Road, Kathmandu",
            "latitude": "27.7045",
            "longitude": "",
        },
    )
    assert resp_half_coords.status_code == 400
    assert b"both latitude and longitude" in resp_half_coords.data

    # Out-of-range latitude
    resp_oob_lat = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Fire",
            "severity": "High",
            "description": "Large electrical fire inside ground floor shop.",
            "location": "New Road, Kathmandu",
            "latitude": "95.5",
            "longitude": "85.32",
        },
    )
    assert resp_oob_lat.status_code == 400
    assert b"between -90 and 90" in resp_oob_lat.data

    # Non-numeric / NaN coordinates
    for bad_lat in ("not-a-number", "nan", "inf"):
        resp_bad = client.post(
            "/report/emergency/submit",
            data={
                "emergency_type": "Fire",
                "severity": "High",
                "description": "Large electrical fire inside ground floor shop.",
                "location": "New Road, Kathmandu",
                "latitude": bad_lat,
                "longitude": "85.32",
            },
        )
        assert resp_bad.status_code == 400

    with app.app_context():
        assert EmergencyReport.recent_by_user(user["id"]) == []


def test_manual_location_without_gps_permission_succeeds(
    app, client, test_user_and_cleanup
):
    """Simulate GPS permission denied or unavailable: empty lat/lng still saves cleanly."""
    user = test_user_and_cleanup()
    _login_user(client, user["email"], user["password"])

    resp = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Medical Emergency",
            "severity": "Critical",
            "description": "Unconscious pedestrian near Kalanki bus stop needs ambulance.",
            "location": "Kalanki Chowk, Kathmandu",
            "latitude": "",
            "longitude": "",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Emergency report submitted successfully." in resp.data
    assert b"Not provided (manual location recorded)" in resp.data

    match = re.search(rb"RSP-\d{4}-[A-Z0-9]{8}", resp.data)
    assert match, "Expected unique reference ID on confirmation page"
    ref_id = match.group(0).decode("utf-8")

    with app.app_context():
        saved = EmergencyReport.find_by_reference_id(ref_id)
        assert saved is not None
        assert saved["user_id"] == user["id"]
        assert saved["latitude"] is None
        assert saved["longitude"] is None
        assert saved["submitted_at"] is not None
        assert saved["severity"] == "Critical"


def test_gps_timestamp_duplicate_detection_and_unique_reference_ids(
    app, client, test_user_and_cleanup
):
    user = test_user_and_cleanup()
    _login_user(client, user["email"], user["password"])

    # 1. Submit initial report with GPS
    resp1 = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Fire",
            "severity": "High",
            "description": "Transformer fire with heavy black smoke near Thamel intersection.",
            "location": "Thamel Chowk, Kathmandu",
            "latitude": "27.715400",
            "longitude": "85.312300",
        },
        follow_redirects=True,
    )
    assert resp1.status_code == 200
    assert b"27.715400, 85.312300" in resp1.data
    assert b"Copy Reference ID" in resp1.data

    ref1 = re.search(rb"RSP-\d{4}-[A-Z0-9]{8}", resp1.data).group(0).decode("utf-8")

    # 2. Submit similar nearby report -> must flag duplicate first without inserting
    resp_dup_flag = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Fire",
            "severity": "Critical",
            "description": "Electrical transformer burning with thick black smoke in Thamel.",
            "location": "Thamel Main Road, Kathmandu",
            "latitude": "27.715700",
            "longitude": "85.312500",
        },
        follow_redirects=True,
    )
    assert resp_dup_flag.status_code == 200
    assert b"A similar emergency report already exists near this location" in resp_dup_flag.data
    assert ref1.encode() in resp_dup_flag.data
    assert b"Confirm &amp; Submit Separate Report" in resp_dup_flag.data

    with app.app_context():
        assert len(EmergencyReport.recent_by_user(user["id"])) == 1

    # 3. Confirm separate submission -> saves with is_duplicate=1 and duplicate_of=ref1
    resp2 = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Fire",
            "severity": "Critical",
            "description": "Electrical transformer burning with thick black smoke in Thamel.",
            "location": "Thamel Main Road, Kathmandu",
            "latitude": "27.715700",
            "longitude": "85.312500",
            "confirm_duplicate": "1",
            "duplicate_of": ref1,
        },
        follow_redirects=True,
    )
    assert resp2.status_code == 200
    assert b"Submitted as a separate report near an existing incident." in resp2.data
    ref2 = re.search(rb"RSP-\d{4}-[A-Z0-9]{8}", resp2.data).group(0).decode("utf-8")
    assert ref2 != ref1

    with app.app_context():
        saved2 = EmergencyReport.find_by_reference_id(ref2)
        assert saved2 is not None
        assert saved2["is_duplicate"] == 1
        assert saved2["duplicate_of"] == ref1
        assert float(saved2["latitude"]) == pytest.approx(27.7157, abs=1e-5)

    # 4. Legitimate non-duplicate report at different location & type succeeds immediately
    resp3 = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Landslide",
            "severity": "Medium",
            "description": "Debris blocking two lanes of highway after heavy rainfall.",
            "location": "Mugling Highway, Chitwan",
            "latitude": "27.854000",
            "longitude": "84.560000",
        },
        follow_redirects=True,
    )
    assert resp3.status_code == 200
    ref3 = re.search(rb"RSP-\d{4}-[A-Z0-9]{8}", resp3.data).group(0).decode("utf-8")
    assert len({ref1, ref2, ref3}) == 3

    with app.app_context():
        saved3 = EmergencyReport.find_by_reference_id(ref3)
        assert saved3["is_duplicate"] == 0
        assert saved3["duplicate_of"] is None


def test_confirmation_access_restricted_to_owner(
    app, client, test_user_and_cleanup
):
    user_a = test_user_and_cleanup()
    user_b = test_user_and_cleanup()

    _login_user(client, user_a["email"], user_a["password"])
    resp = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Flood",
            "severity": "Low",
            "description": "Water rising near bridge approach road after continuous rain.",
            "location": "Balkhu Bridge, Kathmandu",
        },
        follow_redirects=True,
    )
    ref_a = re.search(rb"RSP-\d{4}-[A-Z0-9]{8}", resp.data).group(0).decode("utf-8")

    client.post("/logout", follow_redirects=True)
    _login_user(client, user_b["email"], user_b["password"])

    forbidden = client.get(f"/report/emergency/confirmation/{ref_a}")
    assert forbidden.status_code == 403


def test_database_connection_failure_handled_gracefully(
    monkeypatch, client, test_user_and_cleanup
):
    user = test_user_and_cleanup()
    _login_user(client, user["email"], user["password"])

    def _broken_db():
        raise pymysql.err.OperationalError(2003, "Simulated MySQL outage")

    monkeypatch.setattr("app.models.emergency_report.get_db_connection", _broken_db)

    resp = client.post(
        "/report/emergency/submit",
        data={
            "emergency_type": "Earthquake",
            "severity": "High",
            "description": "Visible cracks in three-story apartment building walls.",
            "location": "Patan Durbar Square, Lalitpur",
            "latitude": "27.6727",
            "longitude": "85.3253",
        },
    )
    assert resp.status_code == 503
    assert b"database error" in resp.data
    assert b"Patan Durbar Square, Lalitpur" in resp.data
