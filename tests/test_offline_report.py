"""Automated tests for User Story 2.4: Report an emergency without internet."""

import uuid

import pytest

from app import create_app
from app.models.user import User
from app.utils.db import get_db_connection
from app.utils.offlinereport_data import OfflineReportData


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture(autouse=True)
def clear_offline_store():
    OfflineReportData.REPORTS.clear()
    OfflineReportData.PREFERENCES.clear()
    yield
    OfflineReportData.REPORTS.clear()
    OfflineReportData.PREFERENCES.clear()


@pytest.fixture()
def test_user_and_cleanup(app):
    """Create a verified test user and clean up its user row on teardown."""
    created_emails = []

    def _create_verified_user():
        suffix = uuid.uuid4().hex[:8]
        digits = str(int(suffix, 16))[:10].ljust(10, "3")
        email = f"off_{suffix}@example.com"
        phone = f"97{digits[:8]}"
        password = "OfflinePass@123"
        with app.app_context():
            user_id = User.create(
                full_name=f"Offline User {suffix}",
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


def _login_user(client, user):
    resp = client.post(
        "/login",
        data={"identity": user["email"], "password": user["password"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Emergency Operations Overview" in resp.data


def test_offline_report_requires_authentication(client):
    for path in (
        "/offline-report/",
        "/offline-report/submit",
        "/offline-report/sms",
        "/offline-report/sync",
        "/offline-report/battery-saver",
    ):
        method = "GET" if path == "/offline-report/" else "POST"
        resp = client.open(path, method=method)
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith("/login")


def test_offline_report_page_shows_all_capabilities(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    resp = client.get("/offline-report/")
    assert resp.status_code == 200
    assert b"Report an Emergency Without Internet" in resp.data
    assert b"Submit by SMS" in resp.data
    assert b"Battery-Saver Mode" in resp.data
    assert b"Sync When Online" in resp.data
    assert b"Pending Verification" in resp.data
    assert b"offlinereport.js" in resp.data
    assert b'href="sms:' in resp.data
    assert b'name="emergency_type"' in resp.data
    assert b'name="location"' in resp.data
    assert b'name="description"' in resp.data

    # Report page links to the offline report page
    report_page = client.get("/report/")
    assert report_page.status_code == 200
    assert b'href="/offline-report/"' in report_page.data


def test_offline_report_submit_marks_pending_verification(
    client, test_user_and_cleanup
):
    user = test_user_and_cleanup()
    _login_user(client, user)

    # Invalid payload is rejected
    bad = client.post(
        "/offline-report/submit",
        data={"emergency_type": "Fire", "location": "", "description": "short"},
        follow_redirects=True,
    )
    assert bad.status_code == 200
    assert b"Please enter the emergency location." in bad.data
    assert len(OfflineReportData.REPORTS) == 0

    resp = client.post(
        "/offline-report/submit",
        data={
            "emergency_type": "Fire",
            "location": "Patan Durbar Square",
            "description": "Kitchen fire spreading to the second floor. Two people need help.",
            "contact_phone": "9800000000",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Pending Verification" in resp.data
    assert len(OfflineReportData.REPORTS) == 1

    stored = next(iter(OfflineReportData.REPORTS.values()))
    assert stored["source"] == "offline"
    assert stored["user_id"] == user["id"]
    assert stored["verification_status"] == "Pending Verification"
    assert stored["synced"] is True
    assert stored["reference_id"].startswith("OFF-")
    assert stored["reference_id"].encode() in resp.data


def test_offline_report_sms_submission(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    # Empty SMS message is rejected
    bad = client.post(
        "/offline-report/sms",
        data={"message": "", "contact_phone": ""},
        follow_redirects=True,
    )
    assert bad.status_code == 200
    assert b"Please enter the SMS report message." in bad.data

    message = (
        "RESPONZA EMERGENCY\n"
        "TYPE: Flood\n"
        "LOCATION: Balkhu, Kathmandu\n"
        "DETAIL: Water is rising fast near the bridge. Families need rescue."
    )
    resp = client.post(
        "/offline-report/sms",
        data={"message": message, "contact_phone": "9811111111"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"SMS report recorded" in resp.data
    assert b"Pending Verification" in resp.data

    stored = next(iter(OfflineReportData.REPORTS.values()))
    assert stored["source"] == "sms"
    assert stored["emergency_type"] == "Flood"
    assert stored["location"] == "Balkhu, Kathmandu"
    assert "Water is rising fast" in stored["description"]
    assert stored["verification_status"] == "Pending Verification"
    assert stored["reference_id"].encode() in resp.data


def test_offline_queue_sync_when_connection_returns(app, client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    queued = [
        {
            "emergency_type": "Medical Emergency",
            "location": "Bhaktapur Hospital Gate",
            "description": "Elderly man collapsed and is unconscious. Need ambulance urgently.",
            "contact_phone": "9822222222",
        },
        {
            "emergency_type": "Landslide",
            "location": "Chobhar Road",
            "description": "Mud and stones block the road after heavy rain. Vehicles stuck.",
            "contact_phone": "",
        },
    ]
    resp = client.post(
        "/offline-report/sync",
        json={"reports": queued},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["synced_count"] == 2
    assert payload["verification_status"] == "Pending Verification"
    assert len(payload["reference_ids"]) == 2

    stored = OfflineReportData.list_for_user(user["id"])
    assert len(stored) == 2
    assert all(item["synced"] for item in stored)
    assert all(item["source"] == "offline" for item in stored)
    assert all(item["verification_status"] == "Pending Verification" for item in stored)

    # Invalid queued item reports an error but valid items still sync
    bad = client.post(
        "/offline-report/sync",
        json={"reports": [{"emergency_type": "Fire", "location": "", "description": ""}]},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert bad.status_code == 400
    bad_payload = bad.get_json()
    assert bad_payload["ok"] is False
    assert bad_payload["errors"]


def test_sync_marks_unsynced_reports_and_battery_saver(
    app, client, test_user_and_cleanup
):
    user = test_user_and_cleanup()
    _login_user(client, user)

    OfflineReportData.create_report(
        user_id=user["id"],
        emergency_type="Earthquake",
        location="Lalitpur",
        description="Building cracked after shaking. People are outside on the street.",
        source="offline",
        synced=False,
    )

    # Sync without a payload marks existing unsynced reports as synced
    resp = client.post("/offline-report/sync", follow_redirects=True)
    assert resp.status_code == 200
    assert b"Synced 1 report(s)" in resp.data
    assert b"Pending Verification" in resp.data
    assert all(item["synced"] for item in OfflineReportData.REPORTS.values())

    # Battery-saver mode on (checked checkbox sends enabled=1)
    resp_on = client.post(
        "/offline-report/battery-saver",
        data={"enabled": "1"},
        follow_redirects=True,
    )
    assert resp_on.status_code == 200
    assert b"Battery-saver mode is on" in resp_on.data
    assert OfflineReportData.get_battery_saver(user["id"]) is True

    page = client.get("/offline-report/")
    assert b'data-battery-saver="1"' in page.data

    # Unchecked checkbox sends no enabled field and turns battery saver off
    resp_form_off = client.post(
        "/offline-report/battery-saver",
        data={},
        follow_redirects=True,
    )
    assert resp_form_off.status_code == 200
    assert b"Battery-saver mode is off" in resp_form_off.data
    assert OfflineReportData.get_battery_saver(user["id"]) is False

    # Battery-saver mode off (JSON response)
    client.post("/offline-report/battery-saver", data={"enabled": "1"})
    resp_off = client.post(
        "/offline-report/battery-saver",
        json={"enabled": False},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert resp_off.status_code == 200
    assert resp_off.get_json()["battery_saver"] is False
    assert OfflineReportData.get_battery_saver(user["id"]) is False


def test_sms_parsing_ignores_header_and_rejects_placeholders(
    client, test_user_and_cleanup
):
    user = test_user_and_cleanup()
    _login_user(client, user)

    # The unedited prefilled template must not be recorded as a real report
    template = OfflineReportData.build_sms_message()
    resp_placeholder = client.post(
        "/offline-report/sms",
        data={"message": template, "contact_phone": ""},
        follow_redirects=True,
    )
    assert resp_placeholder.status_code == 200
    assert b"Please replace the placeholder text" in resp_placeholder.data
    assert len(OfflineReportData.REPORTS) == 0

    # A real SMS message must not include the RESPONZA EMERGENCY header in details
    resp = client.post(
        "/offline-report/sms",
        data={
            "message": (
                "RESPONZA EMERGENCY\n"
                "TYPE: Fire\n"
                "LOCATION: Patan\n"
                "DETAIL: Kitchen fire on second floor, need help."
            ),
            "contact_phone": "",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    stored = next(iter(OfflineReportData.REPORTS.values()))
    assert stored["description"] == "Kitchen fire on second floor, need help."
    assert "RESPONZA EMERGENCY" not in stored["description"]

    # Missing location falls back to a clear note, and missing type becomes Other
    resp_plain = client.post(
        "/offline-report/sms",
        data={"message": "Please help, our house is surrounded by flood water."},
        follow_redirects=True,
    )
    assert resp_plain.status_code == 200
    reports = OfflineReportData.list_for_user(user["id"])
    plain = [r for r in reports if r["emergency_type"] == "Other"][0]
    assert plain["location"] == "Location not specified in SMS"


def test_sync_empty_queue_returns_json(client, test_user_and_cleanup):
    user = test_user_and_cleanup()
    _login_user(client, user)

    resp = client.post(
        "/offline-report/sync",
        json={"reports": []},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["synced_count"] == 0
    assert payload["message"] == "No pending offline reports to sync."
