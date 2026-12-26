"""Tests for user story 4.2: notification categories and quiet hours."""

import uuid
from datetime import datetime

import pytest

from app import create_app
from app.models.notificationpreferencemodel import NotificationPreferenceModel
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
def preferences_env(app):
    """Create one isolated user with default notification preferences."""
    suffix = uuid.uuid4().hex[:8]
    email = f"prefs_user_{suffix}@example.com"
    digits = str(int(suffix, 16))[:10].ljust(10, "9")

    with app.app_context():
        user_id = User.create(
            full_name=f"Prefs User {suffix}",
            email=email,
            phone=f"98{digits[:8]}",
            password="PrefsUser@123",
            role="user",
            is_verified=1,
        )
        NotificationPreferenceModel.ensure_schema()

    yield {"user_id": user_id, "email": email, "password": "PrefsUser@123"}

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM notification_preferences WHERE user_id = %s",
                    (user_id,),
                )
                cursor.execute(
                    "DELETE FROM users WHERE LOWER(TRIM(email)) = %s AND id != 1",
                    (email.lower(),),
                )
            conn.commit()
        finally:
            conn.close()


def _login(client, env):
    resp = client.post(
        "/login",
        data={"identity": env["email"], "password": env["password"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200


def test_preferences_page_requires_login(client):
    assert client.get("/account/notifications").headers["Location"].endswith("/login")


def test_defaults_then_saved_preferences(app, client, preferences_env):
    _login(client, preferences_env)

    page = client.get("/account/notifications")
    assert page.status_code == 200
    html = page.data.decode("utf-8")
    assert "Quiet hours" in html
    assert 'name="broadcasts"' in html

    resp = client.post(
        "/account/notifications",
        data={
            "sos_updates": "on",
            "quiet_hours_enabled": "on",
            "quiet_start": "23:00",
            "quiet_end": "06:00",
        },
    )
    assert resp.status_code == 302

    with app.app_context():
        saved = NotificationPreferenceModel.get(preferences_env["user_id"])

    assert saved["broadcasts"] is False
    assert saved["chat"] is False
    assert saved["weather"] is False
    assert saved["sos_updates"] is True
    assert saved["quiet_hours_enabled"] is True
    assert saved["quiet_start"] == "23:00"
    assert saved["quiet_end"] == "06:00"


def test_critical_alerts_ignore_the_broadcast_switch(app, client, preferences_env):
    _login(client, preferences_env)
    client.post(
        "/account/notifications",
        data={"sos_updates": "on"},  # broadcasts switched off
    )

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO notifications (
                        user_id, source, source_hash, title, area, message,
                        severity, delivery_status
                    )
                    VALUES (%s, 'official_alert', %s, 'Critical flood', 'Kathmandu',
                            'Move to higher ground', 'critical', 'active'),
                           (%s, 'official_alert', %s, 'Advisory', 'Kathmandu',
                            'Stay alert', 'advisory', 'active')
                    """,
                    (
                        str(preferences_env["user_id"]),
                        uuid.uuid4().hex,
                        str(preferences_env["user_id"]),
                        uuid.uuid4().hex,
                    ),
                )
            conn.commit()
        finally:
            conn.close()

    with app.app_context():
        from app.models.notificationmodel import NotificationModel

        titles = [item["title"] for item in NotificationModel.list_for_user(preferences_env["user_id"])]

    assert "Critical flood" in titles
    assert "Advisory" not in titles


def test_quiet_hours_cross_midnight():
    preferences = {
        "quiet_hours_enabled": True,
        "quiet_start": "22:00",
        "quiet_end": "07:00",
    }
    assert NotificationPreferenceModel.in_quiet_hours(
        preferences, datetime(2026, 1, 1, 23, 30)
    )
    assert NotificationPreferenceModel.in_quiet_hours(
        preferences, datetime(2026, 1, 1, 6, 30)
    )
    assert not NotificationPreferenceModel.in_quiet_hours(
        preferences, datetime(2026, 1, 1, 12, 0)
    )
