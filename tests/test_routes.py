"""Route, template, and integrated feature tests."""


def test_main_pages_return_200(client):
    routes = [
        "/",
        "/dashboard",
        "/login",
        "/register",
        "/report",
        "/report/sos",
        "/map",
        "/incidents",
        "/alerts",
        "/alerts/history",
        "/admin",
        "/security",
    ]
    for route in routes:
        response = client.get(route)
        assert response.status_code == 200, f"Expected 200 for {route}, got {response.status_code}"


def test_static_assets_served(client):
    assert client.get("/static/css/style.css").status_code == 200
    assert client.get("/static/css/auth.css").status_code == 200
    assert client.get("/static/js/script.js").status_code == 200
    assert client.get("/static/images/responza-logo.jpg").status_code == 200


def test_404_error_page(client):
    response = client.get("/nonexistent-route-xyz")
    assert response.status_code == 404
    assert b"Page Not Found" in response.data


def test_sos_tap_voice_and_silent(client):
    # Tap SOS
    tap = client.post(
        "/report/sos",
        data={"etype": "medical", "mode": "tap"},
        follow_redirects=True,
    )
    assert tap.status_code == 200
    assert b"SOS sent" in tap.data
    assert b"Medical" in tap.data

    # Voice SOS missing trigger word
    bad_voice = client.post(
        "/report/sos",
        data={"etype": "fire", "mode": "voice", "command": "hello world"},
    )
    assert bad_voice.status_code == 200
    assert b"No trigger word heard" in bad_voice.data

    # Voice SOS with trigger word
    ok_voice = client.post(
        "/report/sos",
        data={"etype": "fire", "mode": "voice", "command": "Help fire!"},
        follow_redirects=True,
    )
    assert ok_voice.status_code == 200
    assert b"TEXT SUMMARY FROM YOUR VOICE COMMAND" in ok_voice.data


def test_safety_checkin_contacts_and_admin(client):
    add = client.post(
        "/alerts/add-contact",
        data={"name": "Asha", "phone": "9800000000", "relationship": "Sister"},
        follow_redirects=True,
    )
    assert add.status_code == 200
    assert b"Emergency contact added successfully!" in add.data

    safe = client.post(
        "/alerts/mark-safe",
        data={"region": "Lalitpur"},
        follow_redirects=True,
    )
    assert safe.status_code == 200
    assert b"You are safe! Your check-in has been recorded." in safe.data

    admin = client.get("/admin")
    assert admin.status_code == 200
    assert b"Lalitpur" in admin.data
    assert b"Pending responder approvals" in admin.data


def test_security_consent_and_deletion(client):
    resp = client.post(
        "/security/consent",
        data={"action": "save", "hospitals": "on"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"1 Enabled" in resp.data

    ok = client.post(
        "/security/deletion",
        data={"action": "submit_deletion", "confirm_phrase": "DELETE", "reason": "Account cleanup"},
        follow_redirects=True,
    )
    assert ok.status_code == 200
    assert b"Queued" in ok.data
