"""Tests for user story 2.3: community hazard reports."""

import uuid

import pytest

from app import create_app
from app.models.hazardreportmodel import CommunityHazardModel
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
def hazard_env(app):
    """Create isolated user and admin accounts for hazard tests."""
    suffix = uuid.uuid4().hex[:8]
    admin_email = f"hazard_admin_{suffix}@example.com"
    user_email = f"hazard_user_{suffix}@example.com"
    digits = str(int(suffix, 16))[:10].ljust(10, "5")

    app.config["ADMIN_EMAIL"] = admin_email
    app.config["ADMIN_PASSWORD"] = "HazardAdmin@123"

    with app.app_context():
        admin = User.ensure_admin_account(
            email=admin_email,
            full_name=f"Hazard Admin {suffix}",
            password="HazardAdmin@123",
        )
        user_id = User.create(
            full_name=f"Hazard User {suffix}",
            email=user_email,
            phone=f"97{digits[:8]}",
            password="HazardUser@123",
            role="user",
            is_verified=1,
        )
        CommunityHazardModel.ensure_schema()

    yield {
        "admin_email": admin_email,
        "admin_pw": "HazardAdmin@123",
        "admin_id": admin["id"],
        "user_email": user_email,
        "user_id": user_id,
    }

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM community_hazard_reports WHERE user_id = %s",
                    (user_id,),
                )
                cursor.execute(
                    "DELETE FROM users WHERE LOWER(TRIM(email)) IN (%s, %s) AND id != 1",
                    (admin_email.lower(), user_email.lower()),
                )
            conn.commit()
        finally:
            conn.close()


def _login_user(client, env):
    resp = client.post(
        "/login",
        data={"identity": env["user_email"], "password": "HazardUser@123"},
        follow_redirects=True,
    )
    assert resp.status_code == 200


def _login_admin(client, env):
    resp = client.post(
        "/admin/login",
        data={"email": env["admin_email"], "password": env["admin_pw"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200


def test_hazard_pages_require_login(client):
    assert client.get("/hazards/").headers["Location"].endswith("/login")
    assert client.get("/hazards/admin").headers["Location"].endswith("/admin/login")


def test_hazard_report_needs_moderator_verification(app, client, hazard_env):
    _login_user(client, hazard_env)

    resp = client.post(
        "/hazards/report",
        data={
            "category": "Flood",
            "description": "Water above knee level on the main road",
            "location": "Balkhu, Kathmandu",
        },
    )
    assert resp.status_code == 302

    page = client.get("/hazards/").data.decode("utf-8")
    assert "Water above knee level on the main road" in page
    assert "Waiting for verification" in page

    # The verified panel must not show the new report yet.
    verified_part = page.split("Waiting for verification")[0]
    assert "Water above knee level on the main road" not in verified_part

    admin_client = app.test_client()
    _login_admin(admin_client, hazard_env)
    moderation = admin_client.get("/hazards/admin").data.decode("utf-8")
    assert "Water above knee level on the main road" in moderation

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id FROM community_hazard_reports
                    WHERE user_id = %s
                    ORDER BY id DESC LIMIT 1
                    """,
                    (hazard_env["user_id"],),
                )
                hazard_id = cursor.fetchone()["id"]
        finally:
            conn.close()

    approve = admin_client.post(f"/hazards/admin/{hazard_id}/verify")
    assert approve.status_code == 302

    page = client.get("/hazards/").data.decode("utf-8")
    verified_part = page.split("Waiting for verification")[0]
    assert "Water above knee level on the main road" in verified_part


def test_hazard_confirm_counts_once_per_user(app, client, hazard_env):
    with app.app_context():
        hazard_id = CommunityHazardModel.create(
            user_id=hazard_env["user_id"],
            category="Blocked road",
            description="Tree fell across the road",
            location="Kirtipur",
        )
        CommunityHazardModel.set_status(hazard_id, "verified", hazard_env["admin_id"])

    _login_user(client, hazard_env)
    client.post(f"/hazards/{hazard_id}/confirm")
    page = client.get("/hazards/").data.decode("utf-8")
    assert "Tree fell across the road" in page
    assert "1 confirmation" in page
    assert "You confirmed this" in page

    # A second confirmation from the same user adds nothing.
    client.post(f"/hazards/{hazard_id}/confirm")
    page = client.get("/hazards/").data.decode("utf-8")
    assert "1 confirmation" in page


def test_hazard_rejects_bad_category(app, client, hazard_env):
    _login_user(client, hazard_env)
    resp = client.post(
        "/hazards/report",
        data={
            "category": "Alien invasion",
            "description": "Not a real category",
            "location": "Somewhere",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Choose a valid hazard category." in resp.data

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS total FROM community_hazard_reports
                    WHERE description = 'Not a real category'
                    """
                )
                assert cursor.fetchone()["total"] == 0
        finally:
            conn.close()
