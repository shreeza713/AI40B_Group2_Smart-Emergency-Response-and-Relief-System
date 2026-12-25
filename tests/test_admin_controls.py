"""Automated tests for admin-only user, report, and announcement controls."""

import csv
from io import StringIO
import uuid

import pytest

from app import create_app
from app.models.announcementmodel import AnnouncementModel
from app.models.emergency_report import EmergencyReport
from app.models.user import User
from app.utils.db import get_db_connection


@pytest.fixture()
def app():
    application = create_app(testing=True)
    with application.app_context():
        AnnouncementModel.ensure_schema()
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin_env(app):
    suffix = uuid.uuid4().hex[:8]
    admin_email = f"ctrl_admin_{suffix}@example.com"
    admin_pw = "CtrlAdmin@123"
    user_email = f"ctrl_user_{suffix}@example.com"
    user_pw = "CtrlUser@123"
    digits = str(int(suffix, 16))[:10].ljust(10, "4")
    title_tag = f"CTRL-{suffix}"

    app.config["ADMIN_EMAIL"] = admin_email
    app.config["ADMIN_PASSWORD"] = admin_pw

    with app.app_context():
        admin_row = User.ensure_admin_account(
            email=admin_email,
            full_name=f"Control Admin {suffix}",
            password=admin_pw,
        )
        user_id = User.create(
            full_name=f"Control User {suffix}",
            email=user_email,
            phone=f"97{digits[:8]}",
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
        "title_tag": title_tag,
    }

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM site_announcements WHERE title LIKE %s",
                    (f"{title_tag}%",),
                )
                cursor.execute(
                    "DELETE FROM emergency_reports WHERE user_id = %s", (user_id,)
                )
                cursor.execute(
                    "DELETE FROM users WHERE LOWER(TRIM(email)) IN (%s, %s)",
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


def test_admin_control_pages_require_admin(client, admin_env):
    for path in (
        "/admin/users",
        "/admin/reports",
        "/admin/reports/export",
        "/admin/reports/export/preview",
        "/admin/reports/export/download",
        "/admin/announcements",
    ):
        resp = client.get(path)
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith("/admin/login")

    _login_user(client, admin_env)
    for path in (
        "/admin/users",
        "/admin/reports",
        "/admin/reports/export",
        "/admin/reports/export/preview",
        "/admin/reports/export/download",
        "/admin/announcements",
    ):
        resp = client.get(path, follow_redirects=True)
        assert b"not authorized to access the admin dashboard" in resp.data


def test_admin_data_export_page_has_filters_and_privacy_notice(client, admin_env):
    _login_admin(client, admin_env)

    report_control = client.get("/admin/reports")
    assert b'href="/admin/reports/export"' in report_control.data
    assert b">Data Export</a>" in report_control.data

    page = client.get("/admin/reports/export")

    assert page.status_code == 200
    assert b'href="/admin/reports/"' in page.data
    assert b"Back to Report Control" in page.data
    assert b"From date" in page.data
    assert b"To date" in page.data
    assert b"Last 7 days" in page.data
    assert b"Last 30 days" in page.data
    assert b"All time" in page.data
    assert b"Emergency type" in page.data
    assert b"Severity" in page.data
    assert b"Status" in page.data
    assert b"CSV" in page.data
    assert b"JSON" in page.data
    assert b"Personal information and exact location data are removed" in page.data
    assert b"Download anonymized CSV" in page.data
    assert b"Preparing export..." in page.data
    assert b"No matching incident records found." in page.data
    assert b'id="data-export-status"' in page.data
    assert b'role="status" aria-live="polite"' in page.data
    assert b'id="export-from-date" name="from_date"' in page.data
    assert b'id="export-to-date" name="to_date"' in page.data
    assert b'id="export-emergency-type" name="emergency_type"' in page.data
    assert b'id="export-severity" name="severity"' in page.data
    assert b'id="export-status" name="status"' in page.data
    assert b'id="export-format-csv" name="format" value="csv"' in page.data
    assert b'id="export-format-json" name="format" value="json"' in page.data
    assert b"The from date cannot be after the to date." in page.data
    assert b"toDate.focus()" in page.data

    preview = client.get("/admin/reports/export/preview")
    assert preview.status_code == 200
    assert b'"count"' in preview.data

    download = client.get("/admin/reports/export/download")
    assert download.status_code in (200, 404)


def test_admin_anonymized_export_download(app, client, admin_env):
    app.config["ANONYMIZED_EXPORT_MIN_INTERVAL_SECONDS"] = 0
    with app.app_context():
        report = EmergencyReport.create(
            user_id=admin_env["user_id"],
            emergency_type="Flood",
            severity="High",
            description="Sensitive witness and address details must not be exported.",
            location="Sensitive exact district location",
        )

    _login_admin(client, admin_env)

    preview = client.get(
        "/admin/reports/export/preview",
        query_string={
            "emergency_type": "Flood",
            "severity": "High",
        },
    )
    assert preview.status_code == 200
    assert preview.get_json()["count"] >= 1

    download = client.get(
        "/admin/reports/export/download",
        query_string={
            "emergency_type": "Flood",
            "severity": "High",
            "format": "csv",
        },
    )
    assert download.status_code == 200
    assert download.headers["Content-Type"].startswith("text/csv")
    assert "attachment" in download.headers["Content-Disposition"]
    assert "anonymized-incidents-" in download.headers["Content-Disposition"]
    assert "no-store" in download.headers["Cache-Control"]
    assert download.headers["Pragma"] == "no-cache"

    csv_text = download.get_data(as_text=True)
    assert "anonymous_id" in csv_text
    assert "emergency_type" in csv_text
    assert "submitted_month" in csv_text
    assert "Flood" in csv_text
    assert report["reference_id"] not in csv_text
    assert "Sensitive exact district location" not in csv_text
    assert "Sensitive witness and address details" not in csv_text
    assert admin_env["user_email"] not in csv_text
    assert ",id," not in csv_text
    assert ",user_id," not in csv_text

    json_download = client.get(
        "/admin/reports/export/download",
        query_string={
            "emergency_type": "Flood",
            "severity": "High",
            "format": "json",
        },
    )
    assert json_download.status_code == 200
    json_records = json_download.get_json()
    assert json_records
    assert set(json_records[0]) == {
        "anonymous_id",
        "emergency_type",
        "severity",
        "submitted_month",
        "status",
        "is_duplicate",
    }

    invalid_range = client.get(
        "/admin/reports/export/download",
        query_string={
            "from_date": "2026-12-31",
            "to_date": "2026-12-01",
        },
    )
    assert invalid_range.status_code == 400
    assert b"from date cannot be after" in invalid_range.data


def test_admin_export_filters_only_return_matching_records_and_do_not_mutate(app, client, admin_env):
    app.config["ANONYMIZED_EXPORT_MIN_INTERVAL_SECONDS"] = 0
    with app.app_context():
        matching = EmergencyReport.create(
            user_id=admin_env["user_id"],
            emergency_type="Fire",
            severity="Critical",
            description="A matching fire incident description for export testing.",
            location="Private street address",
        )
        nonmatching = EmergencyReport.create(
            user_id=admin_env["user_id"],
            emergency_type="Flood",
            severity="Low",
            description="A different flood incident description for filter testing.",
            location="Private river address",
        )

    _login_admin(client, admin_env)
    response = client.get(
        "/admin/reports/export/download",
        query_string={
            "emergency_type": "Fire",
            "severity": "Critical",
            "format": "csv",
        },
    )
    assert response.status_code == 200

    rows = list(csv.DictReader(StringIO(response.get_data(as_text=True).lstrip("\ufeff"))))
    assert rows
    assert all(row["emergency_type"] == "Fire" for row in rows)
    assert all(row["severity"] == "Critical" for row in rows)
    assert all(row["anonymous_id"].startswith("INC-") for row in rows)
    assert matching["reference_id"] not in response.get_data(as_text=True)
    assert nonmatching["reference_id"] not in response.get_data(as_text=True)
    assert "Private street address" not in response.get_data(as_text=True)
    assert "matching fire incident description" not in response.get_data(as_text=True)

    with app.app_context():
        saved_matching = EmergencyReport.find_by_reference_id(matching["reference_id"])
        saved_nonmatching = EmergencyReport.find_by_reference_id(nonmatching["reference_id"])
        assert saved_matching["status"] == "Submitted"
        assert saved_nonmatching["status"] == "Submitted"


def test_admin_export_empty_result_and_database_failure_are_safe(
    app, client, admin_env, monkeypatch
):
    _login_admin(client, admin_env)
    app.config["ANONYMIZED_EXPORT_MIN_INTERVAL_SECONDS"] = 0

    monkeypatch.setattr(
        EmergencyReport,
        "admin_anonymized_export_count",
        classmethod(lambda cls, **filters: 0),
    )
    empty = client.get("/admin/reports/export/download")
    assert empty.status_code == 404
    assert empty.get_json()["error"] == "No matching incident records found."

    def fail_count(cls, **filters):
        raise RuntimeError("sensitive database failure details")

    monkeypatch.setattr(
        EmergencyReport,
        "admin_anonymized_export_count",
        classmethod(fail_count),
    )
    failure = client.get("/admin/reports/export/download")
    assert failure.status_code == 500
    assert b"Download failed. Please try again." in failure.data
    assert b"sensitive database failure details" not in failure.data


def test_admin_export_csv_escapes_formula_values(client, admin_env, monkeypatch, app):
    app.config["ANONYMIZED_EXPORT_MIN_INTERVAL_SECONDS"] = 0
    _login_admin(client, admin_env)
    monkeypatch.setattr(
        EmergencyReport,
        "admin_anonymized_export_count",
        classmethod(lambda cls, **filters: 1),
    )
    monkeypatch.setattr(
        EmergencyReport,
        "admin_anonymized_export",
        classmethod(
            lambda cls, **filters: iter(
                [
                    {
                        "anonymous_id": "=1+1",
                        "emergency_type": "+Fire",
                        "severity": "-High",
                        "submitted_month": "@2026-12",
                        "status": "Submitted",
                        "is_duplicate": False,
                    }
                ]
            )
        ),
    )

    response = client.get("/admin/reports/export/download")
    assert response.status_code == 200
    contents = response.get_data(as_text=True)
    assert "'=1+1" in contents
    assert "'+Fire" in contents
    assert "'-High" in contents
    assert "'@2026-12" in contents


def test_admin_anonymized_export_rejects_invalid_filters(client, admin_env):
    _login_admin(client, admin_env)

    response = client.get(
        "/admin/reports/export/download",
        query_string={"severity": "Extreme"},
    )
    assert response.status_code == 400
    assert b"valid severity" in response.data

    response = client.get(
        "/admin/reports/export/download",
        query_string={"format": "xlsx"},
    )
    assert response.status_code == 400
    assert b"CSV or JSON" in response.data


def test_admin_user_management_verify_unlock_and_delete(app, client, admin_env):
    _login_admin(client, admin_env)

    page = client.get("/admin/users")
    assert page.status_code == 200
    assert admin_env["user_email"].encode() in page.data

    # Set user to pending (unverified)
    resp = client.post(
        f"/admin/users/{admin_env['user_id']}/unverify", follow_redirects=True
    )
    assert b"User account set to pending." in resp.data
    with app.app_context():
        assert User.find_by_id(admin_env["user_id"])["is_verified"] == 0

    # Pending user cannot sign in
    resp_login = client.post(
        "/login",
        data={"identity": admin_env["user_email"], "password": admin_env["user_pw"]},
        follow_redirects=True,
    )
    assert b"not verified" in resp_login.data.lower() or b"verify" in resp_login.data.lower()

    # Verify again
    resp = client.post(
        f"/admin/users/{admin_env['user_id']}/verify", follow_redirects=True
    )
    assert b"User account verified." in resp.data

    # Lock then unlock
    with app.app_context():
        User.record_failed_login(admin_env["user_id"])
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE users SET locked_until = DATE_ADD(NOW(), INTERVAL 15 MINUTE) WHERE id = %s",
                    (admin_env["user_id"],),
                )
            conn.commit()
        finally:
            conn.close()

    locked = client.get("/admin/users?status=locked")
    assert admin_env["user_email"].encode() in locked.data
    resp = client.post(
        f"/admin/users/{admin_env['user_id']}/unlock", follow_redirects=True
    )
    assert b"User account unlocked." in resp.data
    with app.app_context():
        assert User.find_by_id(admin_env["user_id"])["locked_until"] is None

    # Admin account cannot be deleted
    resp = client.post(
        f"/admin/users/{admin_env['admin_id']}/delete", follow_redirects=True
    )
    assert b"administrator account cannot be deleted" in resp.data

    # Delete blocked while the user has a report
    with app.app_context():
        report = EmergencyReport.create(
            user_id=admin_env["user_id"],
            emergency_type="Fire",
            severity="High",
            description="Admin control test fire report near the market area.",
            location="Kathmandu",
        )
    resp = client.post(
        f"/admin/users/{admin_env['user_id']}/delete", follow_redirects=True
    )
    assert b"Delete those reports first" in resp.data
    with app.app_context():
        assert User.find_by_id(admin_env["user_id"]) is not None

    # Remove the report, then delete the user
    with app.app_context():
        EmergencyReport.admin_delete(report["id"])
    resp = client.post(
        f"/admin/users/{admin_env['user_id']}/delete", follow_redirects=True
    )
    assert b"User account deleted." in resp.data
    with app.app_context():
        assert User.find_by_id(admin_env["user_id"]) is None


def test_admin_report_control_update_and_delete(app, client, admin_env):
    with app.app_context():
        report = EmergencyReport.create(
            user_id=admin_env["user_id"],
            emergency_type="Flood",
            severity="Medium",
            description="Admin control test flood report along the river bank.",
            location="Kathmandu",
        )

    _login_admin(client, admin_env)
    page = client.get("/admin/reports")
    assert page.status_code == 200
    assert report["reference_id"].encode() in page.data

    resp = client.post(
        f"/admin/reports/{report['id']}/update",
        data={"status": "In Progress", "assigned_resources": "Rescue Team R-02"},
        follow_redirects=True,
    )
    assert b"Report updated." in resp.data
    with app.app_context():
        saved = EmergencyReport.find_by_reference_id(report["reference_id"])
        assert saved["status"] == "In Progress"
        assert saved["assigned_resources"] == "Rescue Team R-02"

    # Invalid status is rejected
    resp = client.post(
        f"/admin/reports/{report['id']}/update",
        data={"status": "Not A Status", "assigned_resources": "X"},
        follow_redirects=True,
    )
    assert b"valid report status" in resp.data

    # Filter by status works
    filtered = client.get("/admin/reports?status=In+Progress")
    assert report["reference_id"].encode() in filtered.data

    resp = client.post(
        f"/admin/reports/{report['id']}/delete", follow_redirects=True
    )
    assert b"Report deleted." in resp.data
    with app.app_context():
        assert EmergencyReport.find_by_reference_id(report["reference_id"]) is None


def test_admin_announcement_shows_on_all_pages_and_can_hide(client, admin_env):
    _login_admin(client, admin_env)

    title = f"{admin_env['title_tag']} Flood watch"
    message = "Move to higher ground and keep your phone charged."
    resp = client.post(
        "/admin/announcements",
        data={"title": title, "message": message, "severity": "warning"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Announcement published on all pages." in resp.data
    assert title.encode() in resp.data

    # Admin sees the banner on the dashboard
    dash = client.get("/admin/dashboard")
    assert title.encode() in dash.data

    # Regular user also sees the banner
    client.post("/admin/logout", follow_redirects=True)
    _login_user(client, admin_env)
    user_dash = client.get("/dashboard")
    assert title.encode() in user_dash.data
    assert message.encode() in user_dash.data

    # Admin hides the announcement
    client.post("/admin/logout", follow_redirects=True)
    _login_admin(client, admin_env)
    page = client.get("/admin/announcements")
    assert title.encode() in page.data

    with client.application.app_context():
        rows = AnnouncementModel.list_all()
        notice = next(a for a in rows if a["title"] == title)
    resp = client.post(
        f"/admin/announcements/{notice['id']}/deactivate", follow_redirects=True
    )
    assert b"Announcement hidden from the site." in resp.data
    assert title.encode() not in client.get("/admin/dashboard").data

    # Show again, then delete
    resp = client.post(
        f"/admin/announcements/{notice['id']}/activate", follow_redirects=True
    )
    assert b"Announcement shown on the site." in resp.data
    assert title.encode() in client.get("/admin/dashboard").data

    resp = client.post(
        f"/admin/announcements/{notice['id']}/delete", follow_redirects=True
    )
    assert b"Announcement deleted." in resp.data
    assert title.encode() not in client.get("/admin/dashboard").data
