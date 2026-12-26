"""Automated tests for User Story 9.1: Admin Live Incident Monitoring Map."""

import uuid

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
def live_map_env(app):
    """Create isolated admin/user accounts and real MySQL emergency reports for testing."""
    suffix = uuid.uuid4().hex[:8]
    admin_email = f"map_admin_{suffix}@example.com"
    admin_pw = "MapAdmin@123"
    user_email = f"map_user_{suffix}@example.com"
    user_pw = "MapUser@123"
    digits = str(int(suffix, 16))[:10].ljust(10, "7")

    app.config["ADMIN_EMAIL"] = admin_email
    app.config["ADMIN_PASSWORD"] = admin_pw

    with app.app_context():
        admin_row = User.ensure_admin_account(
            email=admin_email,
            full_name=f"Map Admin {suffix}",
            password=admin_pw,
        )
        user_id = User.create(
            full_name=f"Map User {suffix}",
            email=user_email,
            phone=f"95{digits[:8]}",
            password=user_pw,
            role="user",
            is_verified=1,
        )

    yield {
        "admin_id": admin_row["id"],
        "admin_email": admin_email,
        "admin_pw": admin_pw,
        "user_id": user_id,
        "user_email": user_email,
        "user_pw": user_pw,
    }

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                # Remove the reports and accounts this test made, so later
                # runs do not see them.
                cursor.execute(
                    "DELETE FROM emergency_reports WHERE user_id = %s",
                    (user_id,),
                )
                cursor.execute(
                    "DELETE FROM users WHERE LOWER(TRIM(email)) IN (%s, %s) AND id != 1",
                    (admin_email.lower(), user_email.lower()),
                )
            conn.commit()
        finally:
            conn.close()


def _login_admin(client, env):
    resp = client.post(
        "/admin/login",
        data={"email": env["admin_email"], "password": env["admin_pw"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Admin panel" in resp.data


def _login_user(client, env):
    resp = client.post(
        "/login",
        data={"identity": env["user_email"], "password": env["user_pw"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200


def test_live_map_requires_admin_authentication(client, live_map_env):
    assert client.get("/admin/live-map").headers["Location"].endswith("/admin/login")
    api_unauth = client.get("/admin/api/incidents")
    assert api_unauth.status_code == 401

    _login_user(client, live_map_env)
    resp_user_map = client.get("/admin/live-map", follow_redirects=True)
    assert b"not authorized to access the admin dashboard" in resp_user_map.data

    api_forbidden = client.get("/admin/api/incidents")
    assert api_forbidden.status_code == 403


def test_live_map_mysql_incidents_filters_and_details(app, client, live_map_env):
    # Create real MySQL emergency reports with varied types, statuses, regions, and GPS
    with app.app_context():
        r_fire = EmergencyReport.create(
            user_id=live_map_env["user_id"],
            emergency_type="Fire",
            severity="Critical",
            description="Warehouse fire reported near central Kathmandu market.",
            location="Asan Chowk, Kathmandu",
            latitude=27.707200,
            longitude=85.312500,
        )
        r_med = EmergencyReport.create(
            user_id=live_map_env["user_id"],
            emergency_type="Medical Emergency",
            severity="High",
            description="Multi-vehicle collision with two injured passengers.",
            location="Jawalakhel, Lalitpur",
            latitude=27.674400,
            longitude=85.312000,
        )
        r_flood = EmergencyReport.create(
            user_id=live_map_env["user_id"],
            emergency_type="Flood",
            severity="Medium",
            description="Flash flood drained after municipal clearance.",
            location="Lakeside, Pokhara",
            latitude=28.209600,
            longitude=83.959500,
        )
        r_unmapped = EmergencyReport.create(
            user_id=live_map_env["user_id"],
            emergency_type="Road Accident",
            severity="Low",
            description="Minor traffic blockage reported manually without GPS.",
            location="Suryabinayak, Bhaktapur",
            latitude=None,
            longitude=None,
        )

        # Update statuses and assigned resources in MySQL
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE emergency_reports SET status = 'Active', assigned_resources = 'Fire Engine Unit 2' WHERE id = %s",
                    (r_fire["id"],),
                )
                cursor.execute(
                    "UPDATE emergency_reports SET status = 'In Progress', assigned_resources = 'Ambulance Alpha-1' WHERE id = %s",
                    (r_med["id"],),
                )
                cursor.execute(
                    "UPDATE emergency_reports SET status = 'Resolved' WHERE id = %s",
                    (r_flood["id"],),
                )
                cursor.execute(
                    "UPDATE emergency_reports SET status = 'Pending' WHERE id = %s",
                    (r_unmapped["id"],),
                )
            conn.commit()
        finally:
            conn.close()

    _login_admin(client, live_map_env)

    # Admin dashboard includes the live map component & Leaflet setup
    resp_dash = client.get("/admin/dashboard")
    assert resp_dash.status_code == 200
    assert b"Live Incident Monitoring Map" in resp_dash.data
    assert b"leaflet.js" in resp_dash.data
    assert r_fire["reference_id"].encode() in resp_dash.data

    # Dedicated Live Map page loads cleanly
    resp_map = client.get("/admin/live-map")
    assert resp_map.status_code == 200
    assert b"Monitor All Active Incidents" in resp_map.data

    # Default JSON feed returns active GPS-mapped incidents only (excludes Resolved & unmapped)
    feed_active = client.get("/admin/api/incidents")
    assert feed_active.status_code == 200
    data_active = feed_active.get_json()
    refs_active = {item["reference_id"] for item in data_active["incidents"]}
    assert r_fire["reference_id"] in refs_active
    assert r_med["reference_id"] in refs_active
    assert r_flood["reference_id"] not in refs_active
    assert r_unmapped["reference_id"] not in refs_active
    assert data_active["unmapped_count"] >= 1

    # Verify required marker detail fields are present from MySQL
    fire_item = next(
        i for i in data_active["incidents"] if i["reference_id"] == r_fire["reference_id"]
    )
    assert fire_item["emergency_type"] == "Fire"
    assert fire_item["severity"] == "Critical"
    assert fire_item["status"] == "Active"
    assert fire_item["assigned_resources"] == "Fire Engine Unit 2"
    assert fire_item["location"] == "Asan Chowk, Kathmandu"
    assert fire_item["latitude"] == pytest.approx(27.7072, abs=1e-5)
    assert fire_item["longitude"] == pytest.approx(85.3125, abs=1e-5)
    assert fire_item["submitted_at"]

    # Filter by Type
    feed_type = client.get("/admin/api/incidents?type=Medical+Emergency&status=active")
    items_type = feed_type.get_json()["incidents"]
    refs_type = {i["reference_id"] for i in items_type}
    assert r_med["reference_id"] in refs_type
    assert r_fire["reference_id"] not in refs_type
    assert all(i["emergency_type"] == "Medical Emergency" for i in items_type)

    # Filter by Status = Resolved
    feed_resolved = client.get("/admin/api/incidents?status=Resolved")
    refs_resolved = {i["reference_id"] for i in feed_resolved.get_json()["incidents"]}
    assert r_flood["reference_id"] in refs_resolved
    assert r_fire["reference_id"] not in refs_resolved

    # Filter by Region
    feed_region = client.get("/admin/api/incidents?status=all&region=Lalitpur")
    items_region = feed_region.get_json()["incidents"]
    refs_region = {i["reference_id"] for i in items_region}
    assert r_med["reference_id"] in refs_region
    assert all("Lalitpur" in i["location"] for i in items_region)

    # Combined filters returning no match
    feed_none = client.get("/admin/api/incidents?type=Earthquake&region=Kathmandu")
    assert feed_none.get_json()["mapped_count"] == 0
