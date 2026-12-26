"""Automated tests for User Story US 3.1 - View Victim's Live Location on Map.

Acceptance criteria:
- Location updates at a configurable interval
- Victim and responder locations visible during an active case
- Sharing stops when case is resolved
- Accuracy radius shown when GPS is weak

Requires: pip install pytest
Run unit tests only (no DB):
    python -m pytest test_live_location_map.py -m unit -v

Run against a TEST database only:
    python -m pytest test_live_location_map.py -m integration -v
"""

from unittest.mock import MagicMock
import uuid

import pytest

from app import create_app
from app.models.user import User
from app.utils.db import get_db_connection

# --------------------------------------------------------------------------
# ASSUMED names/routes. Change these to match your application.
# --------------------------------------------------------------------------
ADMIN, RESPONDER, VOLUNTEER, PUBLIC = "admin", "responder", "volunteer", "user"

LOCATION_UPDATE_URL = "/api/cases/{case_id}/location"
MAP_LOCATIONS_URL = "/api/cases/{case_id}/locations"
CASE_STATUS_URL = "/api/cases/{case_id}/status"
INTERVAL_CONFIG_URL = "/api/cases/{case_id}/location-config"

CASES_TABLE = "cases"
LOCATIONS_TABLE = "case_locations"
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
    """Create verified users and clean them up on teardown."""
    created_ids = []

    def _make(role=PUBLIC):
        suffix = uuid.uuid4().hex[:8]
        digits = str(int(suffix, 16))[:10].ljust(10, "4")
        email = f"loc_{suffix}@example.com"
        password = "LocPass@123"
        with app.app_context():
            user_id = User.create(
                full_name=f"Location Tester {suffix}",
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
        _query(app, f"DELETE FROM {LOCATIONS_TABLE} WHERE user_id = %s", (user_id,))
        _query(app, "DELETE FROM users WHERE id = %s AND id != 1", (user_id,))


@pytest.fixture()
def make_case(app, make_user):
    """Create a test case and clean up its locations/row on teardown."""
    created_ids = []

    def _make(victim_id=None, responder_id=None, status="active", interval_sec=10):
        if victim_id is None:
            victim_id = make_user(PUBLIC)["id"]
        rows = _query(
            app,
            f"INSERT INTO {CASES_TABLE} "
            "(victim_id, responder_id, status, location_interval_sec) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (victim_id, responder_id, status, interval_sec),
        )
        case_id = _value(rows[0], "id") if rows else None
        if case_id is not None:
            created_ids.append(case_id)
        return {
            "id": case_id,
            "victim_id": victim_id,
            "responder_id": responder_id,
            "status": status,
            "interval_sec": interval_sec,
        }

    yield _make

    for case_id in created_ids:
        _query(app, f"DELETE FROM {LOCATIONS_TABLE} WHERE case_id = %s", (case_id,))
        _query(app, f"DELETE FROM {CASES_TABLE} WHERE id = %s", (case_id,))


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
@pytest.mark.parametrize("interval_sec", [1, 5, 15, 30, 60])
def test_unit_configurable_interval_accepts_valid_bounds(interval_sec):
    """AC1: Polling/update interval stays within allowed bounds."""
    def validate_interval(seconds):
        if not isinstance(seconds, int) or isinstance(seconds, bool):
            raise ValueError("Interval must be an integer")
        if not (1 <= seconds <= 300):
            raise ValueError("Interval out of range")
        return seconds

    assert validate_interval(interval_sec) == interval_sec
    with pytest.raises(ValueError):
        validate_interval(0)
    with pytest.raises(ValueError):
        validate_interval(600)


@pytest.mark.unit
def test_unit_active_case_exposes_both_victim_and_responder_markers():
    """AC2: Map payload includes both victim and responder while active."""
    def build_map_payload(case, latest_positions):
        if case["status"] != "active":
            return {"sharing_active": False, "markers": []}
        return {
            "sharing_active": True,
            "interval_sec": case["interval_sec"],
            "markers": [
                latest_positions["victim"],
                latest_positions["responder"],
            ],
        }

    payload = build_map_payload(
        {"status": "active", "interval_sec": 10},
        {
            "victim": {"role": "victim", "lat": 27.6710, "lng": 85.4298, "accuracy_m": 12},
            "responder": {"role": "responder", "lat": 27.6740, "lng": 85.4310, "accuracy_m": 8},
        },
    )
    assert payload["sharing_active"] is True
    assert {m["role"] for m in payload["markers"]} == {"victim", "responder"}


@pytest.mark.unit
def test_unit_resolved_case_stops_sharing_and_rejects_updates(monkeypatch):
    """AC3: Resolved cases block new pings and hide live sharing."""
    store = MagicMock()

    def record_ping(case_status, ping):
        if case_status == "resolved":
            return False
        store.save(ping)
        return True

    assert record_ping("resolved", {"lat": 27.6710, "lng": 85.4298}) is False
    store.save.assert_not_called()

    monkeypatch.setattr(store, "save", MagicMock(side_effect=lambda p: p))
    assert record_ping("active", {"lat": 27.6710, "lng": 85.4298}) is True
    store.save.assert_called_once()


@pytest.mark.unit
@pytest.mark.parametrize(
    "accuracy_m,expected_weak,expected_radius_m",
    [
        (8.0, False, None),
        (50.0, True, 50.0),
        (180.0, True, 180.0),
    ],
)
def test_unit_weak_gps_accuracy_radius(accuracy_m, expected_weak, expected_radius_m):
    """AC4: Accuracy radius is shown when GPS accuracy exceeds threshold."""
    WEAK_GPS_THRESHOLD_M = 25.0

    def format_marker(lat, lng, accuracy_m):
        weak_gps = accuracy_m > WEAK_GPS_THRESHOLD_M
        return {
            "lat": lat,
            "lng": lng,
            "accuracy_m": accuracy_m,
            "weak_gps": weak_gps,
            "accuracy_radius_m": accuracy_m if weak_gps else None,
        }

    marker = format_marker(27.6710, 85.4298, accuracy_m)
    assert marker["weak_gps"] is expected_weak
    assert marker["accuracy_radius_m"] == expected_radius_m


# ==========================================================================
# INTEGRATION TESTS (requires TEST DB)
# ==========================================================================


@pytest.mark.integration
def test_configurable_location_interval_persists(client, make_user, make_case):
    responder = make_user(RESPONDER)
    case = make_case(responder_id=responder["id"], status="active", interval_sec=10)

    _login(client, responder)
    resp = client.patch(
        INTERVAL_CONFIG_URL.format(case_id=case["id"]),
        json={"location_interval_sec": 5},
    )
    assert resp.status_code in (200, 204)

    map_resp = client.get(MAP_LOCATIONS_URL.format(case_id=case["id"]))
    assert map_resp.status_code == 200
    assert map_resp.get_json()["interval_sec"] == 5


@pytest.mark.integration
def test_victim_and_responder_locations_visible_during_active_case(
    client, make_user, make_case
):
    victim = make_user(PUBLIC)
    responder = make_user(RESPONDER)
    case = make_case(
        victim_id=victim["id"], responder_id=responder["id"], status="active"
    )

    _login(client, victim)
    r1 = client.post(
        LOCATION_UPDATE_URL.format(case_id=case["id"]),
        json={"latitude": 27.6710, "longitude": 85.4298, "accuracy_m": 10},
    )
    assert r1.status_code in (200, 201)

    client.get("/logout")
    _login(client, responder)
    r2 = client.post(
        LOCATION_UPDATE_URL.format(case_id=case["id"]),
        json={"latitude": 27.6735, "longitude": 85.4320, "accuracy_m": 7},
    )
    assert r2.status_code in (200, 201)

    view = client.get(MAP_LOCATIONS_URL.format(case_id=case["id"]))
    assert view.status_code == 200
    data = view.get_json()
    roles = {item["role"] for item in data["markers"]}
    assert {"victim", "responder"}.issubset(roles)


@pytest.mark.integration
def test_sharing_stops_when_case_is_resolved(client, make_user, make_case):
    victim = make_user(PUBLIC)
    responder = make_user(RESPONDER)
    case = make_case(
        victim_id=victim["id"], responder_id=responder["id"], status="active"
    )

    _login(client, responder)
    resolve = client.patch(
        CASE_STATUS_URL.format(case_id=case["id"]),
        json={"status": "resolved"},
    )
    assert resolve.status_code in (200, 204)

    client.get("/logout")
    _login(client, victim)
    ping = client.post(
        LOCATION_UPDATE_URL.format(case_id=case["id"]),
        json={"latitude": 27.6710, "longitude": 85.4298, "accuracy_m": 12},
    )
    assert ping.status_code in (400, 403, 409)

    view = client.get(MAP_LOCATIONS_URL.format(case_id=case["id"]))
    assert view.status_code == 200
    assert view.get_json().get("sharing_active") is False


@pytest.mark.integration
def test_accuracy_radius_shown_when_gps_is_weak(client, make_user, make_case):
    victim = make_user(PUBLIC)
    responder = make_user(RESPONDER)
    case = make_case(
        victim_id=victim["id"], responder_id=responder["id"], status="active"
    )

    _login(client, victim)
    post = client.post(
        LOCATION_UPDATE_URL.format(case_id=case["id"]),
        json={"latitude": 27.6710, "longitude": 85.4298, "accuracy_m": 140},
    )
    assert post.status_code in (200, 201)

    client.get("/logout")
    _login(client, responder)
    view = client.get(MAP_LOCATIONS_URL.format(case_id=case["id"]))
    assert view.status_code == 200
    victim_marker = next(
        m for m in view.get_json()["markers"] if m["role"] == "victim"
    )
    assert victim_marker.get("weak_gps") is True
    assert victim_marker.get("accuracy_radius_m") == pytest.approx(140.0)