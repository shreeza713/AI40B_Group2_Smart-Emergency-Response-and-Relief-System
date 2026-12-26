import uuid

import pytest

from app.models.incidentmessagemodel import IncidentMessageModel
from app.models.user import User
from app.utils.db import get_db_connection


@pytest.fixture(autouse=True)
def logged_in_user(app, client):
    """Create a verified user, sign in, and clean it up after the test."""
    suffix = uuid.uuid4().hex[:8]
    email = f"chat_user_{suffix}@example.com"
    password = "ChatUser@123"
    digits = str(int(suffix, 16))[:10].ljust(10, "3")

    with app.app_context():
        User.create(
            full_name=f"Chat User {suffix}",
            email=email,
            phone=f"97{digits[:8]}",
            password=password,
            role="user",
            is_verified=1,
        )

    resp = client.post(
        "/login",
        data={"identity": email, "password": password},
        follow_redirects=True,
    )
    assert resp.status_code == 200

    yield

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM users WHERE LOWER(TRIM(email)) = %s AND id != 1",
                    (email.lower(),),
                )
            conn.commit()
        finally:
            conn.close()

        try:
            IncidentMessageModel.clear()
        except Exception:
            pass


def test_incident_detail_shows_chat_for_assigned_unit(client):
    response = client.get("/incidents/014")

    assert response.status_code == 200
    assert b"Chat with Assigned Responder" in response.data
    assert b"Rescue team R-02" in response.data


def test_chat_message_is_saved_to_selected_unit(client, app):
    response = client.post(
        "/incidents/014",
        data={"unit": "Rescue team R-02", "message": "Confirm the west entrance is clear."},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Confirm the west entrance is clear." in response.data
    with app.app_context():
        messages = IncidentMessageModel.get_for_unit("014", "Rescue team R-02")
        assert messages[0]["sender"] == "Field Coordinator"
        assert IncidentMessageModel.get_for_unit("014", "Fire unit F-04") == []


def test_incident_queue_displays_and_posts_inline_chat(client):
    page = client.get("/incidents/")
    assert page.status_code == 200
    assert b"Chat with assigned responder" in page.data

    response = client.post(
        "/incidents/014",
        data={
            "unit": "Fire unit F-04",
            "message": "Please confirm structural stability.",
            "return_to": "queue",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please confirm structural stability." in response.data
    assert b'id="chat-014"' in response.data


def test_chat_rejects_unassigned_unit(client, app):
    response = client.post(
        "/incidents/014",
        data={"unit": "Unknown unit", "message": "Status update"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Choose an assigned responder to message." in response.data
    with app.app_context():
        assert IncidentMessageModel.get_for_unit("014", "Unknown unit") == []
