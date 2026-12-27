import uuid
from copy import deepcopy

import pytest

from app.controllers import alertscontroller
from app.models import notificationmodel, trackingmodel
from app.models.user import User
from app.utils.db import get_db_connection
from app.utils.safety_data import SafetyData


class FakeCursor:
    def __init__(self):
        self.lastrowid = 17
        self.rowcount = 1
        self.sql = ""
        self.params = ()
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def execute(self, sql, params=()):
        self.sql = sql
        self.params = params
        return self.rowcount

    def fetchone(self):
        return {"unread_count": self.rowcount}

    def fetchall(self):
        return self.rows

    def executemany(self, sql, rows):
        self.sql = sql
        self.params = rows


class FakeConnection:
    def __init__(self):
        self.cursor_instance = FakeCursor()
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self):
        return self.cursor_instance

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


def test_ensure_schema_executes_checked_in_table_definition(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(
        notificationmodel,
        "get_db_connection",
        lambda: connection,
    )

    notificationmodel.NotificationModel.ensure_schema()

    assert "CREATE TABLE IF NOT EXISTS notifications" in connection.cursor_instance.sql
    assert "recipient_name" not in connection.cursor_instance.sql
    assert "recipient_address" not in connection.cursor_instance.sql
    assert connection.committed
    assert connection.closed


def test_mark_read_is_scoped_to_the_owner(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(
        notificationmodel,
        "get_db_connection",
        lambda: connection,
    )

    changed = notificationmodel.NotificationModel.mark_read(17, "user_001")

    assert changed
    assert "WHERE id = %s AND user_id = %s" in connection.cursor_instance.sql
    assert connection.cursor_instance.params == (17, "user_001")
    assert connection.committed


def test_delete_notification_dismisses_without_removing_source_key(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(
        notificationmodel,
        "get_db_connection",
        lambda: connection,
    )

    deleted = notificationmodel.NotificationModel.delete(17, "user_001")

    assert deleted
    assert "SET delivery_status = 'dismissed', is_read = 1" in connection.cursor_instance.sql
    assert "WHERE id = %s AND user_id = %s" in connection.cursor_instance.sql
    assert connection.cursor_instance.params == (17, "user_001")
    assert connection.committed


def test_delete_all_dismisses_notifications_for_user(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(
        notificationmodel,
        "get_db_connection",
        lambda: connection,
    )

    count = notificationmodel.NotificationModel.delete_all("user_001")

    assert count == 1
    assert "SET delivery_status = 'dismissed', is_read = 1" in connection.cursor_instance.sql
    assert "WHERE user_id = %s AND delivery_status <> 'dismissed'" in connection.cursor_instance.sql
    assert connection.cursor_instance.params == ("user_001",)
    assert connection.committed


def test_sync_official_alerts_does_not_restore_dismissed_status(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(
        notificationmodel,
        "get_db_connection",
        lambda: connection,
    )

    notificationmodel.NotificationModel.sync_official_alerts(
        [{
            "id": "WRN-1",
            "title": "Flood warning",
            "area": "Riverside",
            "description": "Water is rising.",
            "severity": "critical",
            "disaster_type": "flood",
            "zone_id": "koteshwor",
        }],
        "user_001",
    )

    assert "delivery_status = VALUES(delivery_status)" not in connection.cursor_instance.sql
    assert connection.cursor_instance.params[0][6] == "/alerts?type=flood&near=koteshwor"


def test_notification_queries_include_donation_updates(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(
        notificationmodel,
        "get_db_connection",
        lambda: connection,
    )

    notificationmodel.NotificationModel.list_for_user("user_001")
    assert "'official_alert', 'donation_submission', 'donation_status'" in connection.cursor_instance.sql

    notificationmodel.NotificationModel.unread_count("user_001")
    assert "'official_alert', 'donation_submission', 'donation_status'" in connection.cursor_instance.sql


def test_new_donation_notifies_each_admin(monkeypatch):
    connection = FakeConnection()
    connection.cursor_instance.rows = [{"id": 1}, {"id": 2}]
    monkeypatch.setattr(
        notificationmodel,
        "get_db_connection",
        lambda: connection,
    )

    count = notificationmodel.NotificationModel.notify_admins_donation(
        {
            "receipt_no": "DON-00042",
            "donor_name": "Sam Donor",
            "donation_type": "Online",
            "amount": 125.5,
        }
    )

    assert count == 2
    assert "donation_submission" in connection.cursor_instance.sql
    assert len(connection.cursor_instance.params) == 2
    assert "DON-00042" in connection.cursor_instance.params[0][3]
    assert connection.committed


def test_donation_review_notifies_the_donor(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(
        notificationmodel,
        "get_db_connection",
        lambda: connection,
    )

    notificationmodel.NotificationModel.notify_donation_status(
        {
            "user_id": 7,
            "receipt_no": "DON-00042",
            "donation_type": "Cash",
            "status": "accepted",
            "verified_amount": 120.0,
            "verified_item_name": None,
            "verified_quantity": None,
            "review_note": None,
        }
    )

    assert "donation_status" in connection.cursor_instance.sql
    assert connection.cursor_instance.params[0] == "7"
    assert connection.cursor_instance.params[2] == "Donation accepted"
    assert "Rs 120.00" in connection.cursor_instance.params[4]
    assert connection.committed


def test_safe_checkin_still_records_user_checkin(client):
    original_contacts = list(SafetyData.emergency_contacts)
    original_checkins = list(SafetyData.checkins)
    SafetyData.emergency_contacts.extend([
        {"id": 11, "name": "Alex", "phone": "100"},
        {"id": 12, "name": "Sam", "phone": "101"},
    ])
    try:
        checkin = SafetyData.record_safe_checkin("Kathmandu")
        assert checkin["status"] == "Safe"
        assert checkin in SafetyData.checkins
    finally:
        SafetyData.emergency_contacts[:] = original_contacts
        SafetyData.checkins[:] = original_checkins


def test_tracking_status_and_eta_updates_remain_in_request_history():
    original = deepcopy(trackingmodel.TrackingModel.REQUESTS["RZ1001"])

    try:
        updated = trackingmodel.TrackingModel.update(
            "RZ1001",
            "En Route",
            "15 minutes",
        )
    finally:
        trackingmodel.TrackingModel.REQUESTS["RZ1001"] = original

    assert updated["status"] == "En Route"
    assert updated["eta"] == "15 minutes"
    assert updated["notifications"] == original["notifications"] + [
        "Your emergency request status changed to En Route.",
        "Your estimated arrival time changed to 15 minutes.",
    ]


def test_mark_read_route_uses_current_user_and_redirects(client, monkeypatch):
    calls = []
    monkeypatch.setattr(
        alertscontroller.NotificationModel,
        "mark_read",
        lambda notification_id, user_id: calls.append((notification_id, user_id)) or True,
    )

    response = client.post("/alerts/notifications/17/read")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/alerts/notifications")
    assert calls == [(17, SafetyData.CURRENT_USER["id"])]


def test_mark_all_read_route_uses_current_user(client, monkeypatch):
    calls = []
    monkeypatch.setattr(
        alertscontroller.NotificationModel,
        "mark_all_read",
        lambda user_id: calls.append(user_id) or 3,
    )

    response = client.post("/alerts/notifications/read-all")

    assert response.status_code == 302
    assert calls == [SafetyData.CURRENT_USER["id"]]


def test_delete_notification_route_uses_current_user(client, monkeypatch):
    calls = []
    monkeypatch.setattr(
        alertscontroller.NotificationModel,
        "delete",
        lambda notification_id, user_id: calls.append((notification_id, user_id)) or True,
    )

    response = client.post("/alerts/notifications/17/delete")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/alerts/notifications")
    assert calls == [(17, SafetyData.CURRENT_USER["id"])]


def test_delete_all_notifications_route_uses_current_user(client, monkeypatch):
    calls = []
    monkeypatch.setattr(
        alertscontroller.NotificationModel,
        "delete_all",
        lambda user_id: calls.append(user_id) or 3,
    )

    response = client.post("/alerts/notifications/delete-all")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/alerts/notifications")
    assert calls == [SafetyData.CURRENT_USER["id"]]


def test_alert_page_displays_official_notifications(app, client):
    suffix = uuid.uuid4().hex[:8]
    email = f"alerts_user_{suffix}@example.com"
    password = "AlertsUser@123"
    digits = str(int(suffix, 16))[:10].ljust(10, "2")

    with app.app_context():
        User.create(
            full_name=f"Alerts User {suffix}",
            email=email,
            phone=f"98{digits[:8]}",
            password=password,
            role="user",
            is_verified=1,
        )

    try:
        login = client.post(
            "/login",
            data={"identity": email, "password": password},
            follow_redirects=True,
        )
        assert login.status_code == 200
        response = client.get("/alerts")
    finally:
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

    assert response.status_code == 200
    assert b"Recent notifications" in response.data
    assert b"Flash Flood" in response.data
    assert b'href="/alerts?type=flood&amp;near=koteshwor"' in response.data
