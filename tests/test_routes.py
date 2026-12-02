"""Route, template, and Story 1.2 workflow tests."""


def test_main_pages_return_200(client):
    routes = ["/", "/dashboard", "/report", "/map", "/incidents", "/alerts", "/admin", "/security"]
    for route in routes:
        response = client.get(route)
        assert response.status_code == 200, f"Expected 200 for {route}, got {response.status_code}"
        assert b"ResponZa" in response.data or b"Marco Reyes" in response.data


def test_static_assets_served(client):
    css_resp = client.get("/static/css/style.css")
    js_resp = client.get("/static/js/script.js")
    assert css_resp.status_code == 200
    assert js_resp.status_code == 200


def test_404_error_page(client):
    response = client.get("/nonexistent-route-xyz")
    assert response.status_code == 404
    assert b"Page Not Found" in response.data


def test_security_consent_save_and_revoke(client):
    resp = client.post(
        "/security/consent",
        data={"action": "save", "hospitals": "on", "relief": "on"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Third-party consent preferences saved." in resp.data
    assert b"2 Enabled" in resp.data

    revoke = client.post(
        "/security/consent",
        data={"action": "revoke_all"},
        follow_redirects=True,
    )
    assert revoke.status_code == 200
    assert b"All third-party sharing consents revoked." in revoke.data
    assert b"Opt-In Only" in revoke.data


def test_security_deletion_validation_and_cancel(client):
    bad = client.post(
        "/security/deletion",
        data={"action": "submit_deletion", "confirm_phrase": "delete", "reason": "Privacy preferences"},
        follow_redirects=True,
    )
    assert bad.status_code == 200
    assert b"Please type DELETE in capital letters" in bad.data

    ok = client.post(
        "/security/deletion",
        data={"action": "submit_deletion", "confirm_phrase": "DELETE", "reason": "Account cleanup"},
        follow_redirects=True,
    )
    assert ok.status_code == 200
    assert b"Account and data deletion request submitted." in ok.data
    assert b"Queued" in ok.data

    cancel = client.post(
        "/security/deletion",
        data={"action": "cancel_deletion"},
        follow_redirects=True,
    )
    assert cancel.status_code == 200
    assert b"Account and data deletion request cancelled." in cancel.data
