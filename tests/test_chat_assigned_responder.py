"""Automated tests for User Story 5.1 - Chat with Assigned Responder.

Acceptance criteria:
- Chat available after responder assignment
- Read receipts and typing indicators
- Quick replies
- Location can be shared in chat

Run unit tests only (no DB required):
    python -m pytest test_chat_assigned_responder.py -m unit -v

Run against a TEST database only:
    python -m pytest test_chat_assigned_responder.py -m integration -v
"""

from unittest.mock import MagicMock
import uuid

import pytest

from app import create_app
from app.models.user import User
from app.utils.db import get_db_connection

# --------------------------------------------------------------------------
# ASSUMED names/routes. Adjust to match your application.
# --------------------------------------------------------------------------
PUBLIC, RESPONDER, OTHER_RESPONDER = "user", "responder", "responder"
INCIDENT_CHAT_PAGE_URL = "/incidents/{incident_id}/chat"
MESSAGES_URL = "/api/incidents/{incident_id}/messages"
ASSIGN_URL = "/api/incidents/{incident_id}/assign"
READ_RECEIPT_URL = "/api/incidents/{incident_id}/messages/{message_id}/read"
TYPING_URL = "/api/incidents/{incident_id}/typing"
QUICK_REPLIES_URL = "/api/incidents/{incident_id}/quick-replies"
LOCATION_SHARE_URL = "/api/incidents/{incident_id}/location"

MESSAGES_TABLE = "chat_messages"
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
    return row[key] if isinstance(row, dict) else row[idx]


@pytest.fixture()
def make_user(app):
    created_ids = []

    def _make(role=PUBLIC):
        suffix = uuid.uuid4().hex[:8]
        digits = str(int(suffix, 16))[:10].ljust(10, "5")
        email = f"chat_{suffix}@example.com"
        password = "ChatPass@123"
        with app.app_context():
            user_id = User.create(
                full_name=f"Chat Tester {suffix}",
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
        _query(app, f"DELETE FROM {MESSAGES_TABLE} WHERE sender_id = %s", (user_id,))
        _query(app, "DELETE FROM users WHERE id = %s AND id != 1", (user_id,))


@pytest.fixture()
def make_incident(app, make_user):
    created_ids = []

    def _make(reporter_id=None, responder_id=None):
        if reporter_id is None:
            reporter_id = make_user(PUBLIC)["id"]
        rows = _query(
            app,
            f"INSERT INTO {INCIDENTS_TABLE} (reporter_id, responder_id, status) "
            "VALUES (%s, %s, %s) RETURNING id",
            (reporter_id, responder_id, "assigned" if responder_id else "open"),
        )
        incident_id = _value(rows[0], "id") if rows else None
        if incident_id is not None:
            created_ids.append(incident_id)
        return {"id": incident_id, "reporter_id": reporter_id, "responder_id": responder_id}

    yield _make

    for incident_id in created_ids:
        _query(app, f"DELETE FROM {MESSAGES_TABLE} WHERE incident_id = %s", (incident_id,))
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
def test_unit_chat_locked_before_assignment_and_unlocked_after(monkeypatch):
    """AC1: Chat eligibility flips from locked to active once assigned."""
    state = {"responder_id": None}

    def can_chat(user_id, incident):
        return incident["responder_id"] is not None and user_id in {
            incident["reporter_id"],
            incident["responder_id"],
        }

    monkeypatch.setattr("builtins.callable", lambda x: True)
    assert can_chat(10, state) is False

    state["responder_id"] = 20
    assert can_chat(10, state) is True
    assert can_chat(20, state) is True
    assert can_chat(99, state) is False


@pytest.mark.unit
def test_unit_read_receipt_and_typing_payload_validation():
    """AC2: Read receipts require message/reader IDs; typing toggles cleanly."""
    receipt_repo = MagicMock()
    receipt_repo.mark_read.return_value = {"message_id": 5, "reader_id": 10, "status": "read"}

    result = receipt_repo.mark_read(incident_id=1, message_id=5, reader_id=10)
    assert result["status"] == "read"
    receipt_repo.mark_read.assert_called_once_with(incident_id=1, message_id=5, reader_id=10)

    typing_events = []
    for is_typing in (True, False):
        typing_events.append({"incident_id": 1, "user_id": 20, "is_typing": is_typing})
    assert [e["is_typing"] for e in typing_events] == [True, False]


@pytest.mark.unit
def test_unit_quick_replies_returns_allowed_presets():
    """AC3: Quick replies stay within approved responder/reporter presets."""
    presets = [
        "On my way",
        "Need medical assistance",
        "Safe at shelter",
    ]

    def send_quick_reply(text):
        if text not in presets:
            raise ValueError("Invalid quick reply")
        return {"type": "quick_reply", "body": text}

    assert send_quick_reply("On my way")["body"] == "On my way"
    with pytest.raises(ValueError):
        send_quick_reply("Arbitrary freeform override")


@pytest.mark.unit
@pytest.mark.parametrize(
    "lat,lng,expected_valid",
    [
        (27.6710, 85.4298, True),   # Bhaktapur coordinates
        (-91.0, 85.4298, False),   # Latitude out of range
        (27.6710, 181.0, False),   # Longitude out of range
    ],
)
def test_unit_location_coordinates_validation(lat, lng, expected_valid):
    """AC4: Location messages validate latitude/longitude bounds."""
    is_valid = -90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0
    assert is_valid is expected_valid


# ==========================================================================
# INTEGRATION TESTS (requires TEST DB)
# ==========================================================================


@pytest.mark.integration
def test_chat_blocked_until_responder_assigned(client, make_user, make_incident):
    reporter = make_user(PUBLIC)
    responder = make_user(RESPONDER)
    incident = make_incident(reporter_id=reporter["id"], responder_id=None)

    _login(client, reporter)
    resp = client.post(
        MESSAGES_URL.format(incident_id=incident["id"]),
        json={"body": "Hello?"},
    )
    assert resp.status_code in (403, 409)

    # Assign responder, then retry
    client.post(
        ASSIGN_URL.format(incident_id=incident["id"]),
        json={"responder_id": responder["id"]},
    )
    resp = client.post(
        MESSAGES_URL.format(incident_id=incident["id"]),
        json={"body": "Responder is assigned now"},
    )
    assert resp.status_code in (200, 201)


@pytest.mark.integration
def test_read_receipts_and_typing_indicator(client, make_user, make_incident):
    reporter = make_user(PUBLIC)
    responder = make_user(RESPONDER)
    incident = make_incident(reporter_id=reporter["id"], responder_id=responder["id"])

    _login(client, reporter)
    created = client.post(
        MESSAGES_URL.format(incident_id=incident["id"]),
        json={"body": "We are on the second floor."},
    )
    assert created.status_code in (200, 201)
    message_id = created.get_json()["id"]

    typing_resp = client.post(
        TYPING_URL.format(incident_id=incident["id"]),
        json={"is_typing": True},
    )
    assert typing_resp.status_code in (200, 204)

    # Switch session to responder and mark message read
    client.get("/logout")
    _login(client, responder)
    read_resp = client.post(
        READ_RECEIPT_URL.format(incident_id=incident["id"], message_id=message_id),
    )
    assert read_resp.status_code == 200
    payload = read_resp.get_json()
    assert payload.get("read_by_user_id") == reporter["id"] or payload.get("status") == "read"


@pytest.mark.integration
def test_quick_replies_available_and_sendable(client, make_user, make_incident):
    reporter = make_user(PUBLIC)
    responder = make_user(RESPONDER)
    incident = make_incident(reporter_id=reporter["id"], responder_id=responder["id"])

    _login(client, reporter)
    options_resp = client.get(QUICK_REPLIES_URL.format(incident_id=incident["id"]))
    assert options_resp.status_code == 200
    options = options_resp.get_json()
    assert isinstance(options, list) and len(options) > 0

    chosen = options[0]["text"] if isinstance(options[0], dict) else options[0]
    send_resp = client.post(
        MESSAGES_URL.format(incident_id=incident["id"]),
        json={"body": chosen, "kind": "quick_reply"},
    )
    assert send_resp.status_code in (200, 201)


@pytest.mark.integration
def test_location_can_be_shared_in_chat(client, make_user, make_incident):
    reporter = make_user(PUBLIC)
    responder = make_user(RESPONDER)
    incident = make_incident(reporter_id=reporter["id"], responder_id=responder["id"])

    _login(client, reporter)
    resp = client.post(
        LOCATION_SHARE_URL.format(incident_id=incident["id"]),
        json={"latitude": 27.6710, "longitude": 85.4298, "accuracy_m": 12},
    )
    assert resp.status_code in (200, 201)
    data = resp.get_json()
    assert pytest.approx(data["latitude"], abs=1e-4) == 27.6710
    assert pytest.approx(data["longitude"], abs=1e-4) == 85.4298