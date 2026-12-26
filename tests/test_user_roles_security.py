"""Automated tests for User Story 1.5 - Manage User Roles & Admin Security.

Requires: pip install pytest pyotp
Run against a TEST database only: python -m pytest test_user_roles_security.py -v
"""

import uuid

import pyotp as py
import pytest

from app import create_app
from app.models.user import User
from app.utils.db import get_db_connection

# --------------------------------------------------------------------------
# ASSUMED names. Change these to match your application.
# --------------------------------------------------------------------------
ADMIN, RESPONDER, VOLUNTEER, PUBLIC = "admin", "responder", "volunteer", "user"
USERS_URL = "/admin/users"
ROLE_URL = "/admin/users/{user_id}/role"          # POST, form field "role"
AUDIT_URL = "/admin/audit-log"
TWO_FACTOR_URL = "/two-factor"                    # POST, form field "code"
AUDIT_TABLE = "audit_logs"                        # actor_id, target_user_id,
                                                  # action, created_at
ROLE_CHANGE_ACTION = "change_role"
# users table columns assumed for 2FA: totp_secret, two_factor_enabled
# --------------------------------------------------------------------------

DASHBOARD_TEXT = b"Emergency Operations Overview"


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
                rows = cursor.fetchall()
            conn.commit()
            return rows
        finally:
            conn.close()


@pytest.fixture()
def make_user(app):
    """Create verified users of any role and remove them on teardown."""
    created_ids = []

    def _make(role=PUBLIC, two_factor=None):
        suffix = uuid.uuid4().hex[:8]
        digits = str(int(suffix, 16))[:10].ljust(10, "3")
        user = {
            "email": f"role_{suffix}@example.com",
            "password": "RolePass@123",
            "secret": None,
        }
        with app.app_context():
            user["id"] = User.create(
                full_name=f"Role Tester {suffix}",
                email=user["email"],
                phone=f"97{digits[:8]}",
                password=user["password"],
                role=role,
                is_verified=1,
            )
        created_ids.append(user["id"])

        # Admins get 2FA by default; pass two_factor=False to leave it off.
        if two_factor is None:
            two_factor = role == ADMIN
        if two_factor:
            user["secret"] = py.random_base32()
            _query(
                app,
                "UPDATE users SET totp_secret = %s, two_factor_enabled = 1 "
                "WHERE id = %s",
                (user["secret"], user["id"]),
            )
        return user

    yield _make

    for user_id in created_ids:
        _query(
            app,
            f"DELETE FROM {AUDIT_TABLE} WHERE actor_id = %s OR target_user_id = %s",
            (user_id, user_id),
        )
        _query(app, "DELETE FROM users WHERE id = %s AND id != 1", (user_id,))


def _password_step(client, user):
    return client.post(
        "/login",
        data={"identity": user["email"], "password": user["password"]},
        follow_redirects=True,
    )


def _login(client, user):
    resp = _password_step(client, user)
    if user["secret"]:
        resp = client.post(
            TWO_FACTOR_URL,
            data={"code": py.TOTP(user["secret"]).now()},
            follow_redirects=True,
        )
    assert resp.status_code == 200
    assert DASHBOARD_TEXT in resp.data


def _role_of(app, user_id):
    return _query(app, "SELECT role FROM users WHERE id = %s", (user_id,))[0]


def _audit_count(app, actor_id, target_id):
    rows = _query(
        app,
        f"SELECT id FROM {AUDIT_TABLE} WHERE actor_id = %s "
        "AND target_user_id = %s AND action = %s",
        (actor_id, target_id, ROLE_CHANGE_ACTION),
    )
    return len(rows)


def _value(row, key):
    """Support both dictionary and tuple cursors."""
    return row[key] if isinstance(row, dict) else row[0]


# AC1: Admin, Responder, Volunteer and Public roles
@pytest.mark.parametrize("role", [ADMIN, RESPONDER, VOLUNTEER, PUBLIC])
def test_each_role_is_saved_and_can_log_in(app, client, make_user, role):
    user = make_user(role)
    assert _value(_role_of(app, user["id"]), "role") == role
    _login(client, user)


def test_invalid_role_is_rejected(app, client, make_user):
    admin, target = make_user(ADMIN), make_user()
    _login(client, admin)
    resp = client.post(
        ROLE_URL.format(user_id=target["id"]), data={"role": "superuser"}
    )
    assert resp.status_code == 400
    assert _value(_role_of(app, target["id"]), "role") == PUBLIC


# AC2: Permissions restricted by role
def test_admin_pages_require_authentication(client):
    for url in (USERS_URL, AUDIT_URL):
        assert client.get(url).headers["Location"].endswith("/login")
    resp = client.post(ROLE_URL.format(user_id=999999), data={"role": ADMIN})
    assert resp.headers["Location"].endswith("/login")


@pytest.mark.parametrize("role", [RESPONDER, VOLUNTEER, PUBLIC])
def test_non_admin_is_forbidden(app, client, make_user, role):
    user = make_user(role)
    _login(client, user)
    assert client.get(USERS_URL).status_code == 403
    assert client.get(AUDIT_URL).status_code == 403

    # Attempt to promote themselves
    resp = client.post(ROLE_URL.format(user_id=user["id"]), data={"role": ADMIN})
    assert resp.status_code == 403
    assert _value(_role_of(app, user["id"]), "role") == role


def test_admin_can_open_admin_pages(client, make_user):
    _login(client, make_user(ADMIN))
    assert client.get(USERS_URL).status_code == 200
    assert client.get(AUDIT_URL).status_code == 200


# AC3: Admin actions recorded in an audit log
def test_role_change_is_recorded_in_audit_log(app, client, make_user):
    admin, target = make_user(ADMIN), make_user()
    _login(client, admin)

    resp = client.post(
        ROLE_URL.format(user_id=target["id"]),
        data={"role": VOLUNTEER},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert _value(_role_of(app, target["id"]), "role") == VOLUNTEER
    assert _audit_count(app, admin["id"], target["id"]) == 1

    rows = _query(
        app,
        f"SELECT created_at FROM {AUDIT_TABLE} WHERE actor_id = %s",
        (admin["id"],),
    )
    assert _value(rows[0], "created_at") is not None


def test_rejected_change_is_not_logged_as_a_role_change(app, client, make_user):
    admin, target = make_user(ADMIN), make_user()
    _login(client, admin)
    client.post(ROLE_URL.format(user_id=target["id"]), data={"role": "superuser"})
    assert _audit_count(app, admin["id"], target["id"]) == 0


# AC4: Admin accounts require two-factor authentication
def test_password_alone_does_not_log_in_an_admin(client, make_user):
    resp = _password_step(client, make_user(ADMIN))
    assert DASHBOARD_TEXT not in resp.data
    assert client.get(USERS_URL).status_code in (302, 403)


def test_admin_without_2fa_setup_cannot_use_admin_pages(client, make_user):
    _password_step(client, make_user(ADMIN, two_factor=False))
    assert client.get(USERS_URL).status_code in (302, 403)


def test_wrong_2fa_code_is_rejected(client, make_user):
    admin = make_user(ADMIN)
    _password_step(client, admin)

    totp = py.TOTP(admin["secret"])
    wrong = next(
        code for code in ("000000", "111111", "222222")
        if not totp.verify(code, valid_window=1)
    )
    resp = client.post(TWO_FACTOR_URL, data={"code": wrong}, follow_redirects=True)
    assert DASHBOARD_TEXT not in resp.data
    assert client.get(USERS_URL).status_code in (302, 403)