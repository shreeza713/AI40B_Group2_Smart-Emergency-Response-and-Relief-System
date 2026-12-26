"""Tests for US 5.4 Commit 2: Backend English & Nepali translation support and Flask session/cookie persistence."""

import re

from app.models.guide import PreparednessGuide
from app.models.user import User
from app.utils.translations import (
    LANGUAGE_COOKIE_NAME,
    TRANSLATIONS,
    get_all_translations,
    get_domain_translations,
    normalize_language,
    resolve_language,
    translate,
)


def _authenticate_user(client, monkeypatch):
    monkeypatch.setattr(
        User,
        "find_by_id",
        staticmethod(
            lambda uid: {
                "id": uid,
                "full_name": "Sita Gurung",
                "email": "sita@example.com",
                "role": "user",
                "is_verified": 1,
            }
        ),
    )
    with client.session_transaction() as sess:
        sess["user_id"] = 77
        sess["user_role"] = "user"
        sess["auth_portal"] = "user"


def test_translation_catalog_domains_and_keys_are_aligned():
    en_domains = set(TRANSLATIONS["en"].keys())
    ne_domains = set(TRANSLATIONS["ne"].keys())
    assert en_domains == ne_domains
    assert {"nav", "topbar", "language", "common", "dashboard", "guides", "pages"}.issubset(
        en_domains
    )

    for domain in en_domains:
        assert set(TRANSLATIONS["en"][domain].keys()) == set(
            TRANSLATIONS["ne"][domain].keys()
        ), f"Key mismatch in translation domain '{domain}'"


def test_translation_helpers_fallback_and_precedence():
    assert normalize_language("ne") == "ne"
    assert normalize_language("NE ") == "ne"
    assert normalize_language("es") == "en"

    assert resolve_language(query_lang="ne", session_lang="en", cookie_lang="en") == "ne"
    assert resolve_language(query_lang="", session_lang="ne", cookie_lang="en") == "ne"
    assert resolve_language(query_lang=None, session_lang=None, cookie_lang="ne") == "ne"
    assert resolve_language(query_lang="fr", session_lang="de", cookie_lang=None) == "en"

    assert translate("nav.dashboard", "en") == "Dashboard"
    assert translate("nav.dashboard", "ne") == "ड्यासबोर्ड"
    assert translate("topbar.units_on_duty", "ne", count=247) == "247 एकाइहरू कार्यरत"
    assert translate("unknown.missing_key", "ne") == "unknown.missing_key"

    nav_ne = get_domain_translations("nav", "ne")
    assert nav_ne["guides"] == "गाइडहरू"
    all_ne = get_all_translations("ne")
    assert all_ne["dashboard"]["overview_heading"] == "आपतकालीन सञ्चालन सारांश"


def test_language_endpoints_set_session_cookie_and_block_open_redirects(client, monkeypatch):
    _authenticate_user(client, monkeypatch)

    # JSON endpoint sets session + cookie
    resp_json = client.post(
        "/set-language",
        json={"lang": "ne"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert resp_json.status_code == 200
    body = resp_json.get_json()
    assert body["status"] == "ok"
    assert body["lang"] == "ne"
    assert "नेपाली" in body["message"]
    assert f"{LANGUAGE_COOKIE_NAME}=ne" in resp_json.headers.get("Set-Cookie", "")

    # Direct GET endpoint supports safe local redirect and blocks external hosts
    resp_ext = client.get("/language/en?next=https://evil.example.com/phish")
    assert resp_ext.status_code == 302
    assert resp_ext.headers["Location"].endswith("/dashboard") or resp_ext.headers["Location"].endswith("/")

    resp_local = client.get("/language/ne?next=/security")
    assert resp_local.status_code == 302
    assert resp_local.headers["Location"].endswith("/security")
    assert f"{LANGUAGE_COOKIE_NAME}=ne" in resp_local.headers.get("Set-Cookie", "")


def test_selected_language_persists_across_pages_and_session_clear(client, monkeypatch):
    _authenticate_user(client, monkeypatch)
    monkeypatch.setattr(
        PreparednessGuide,
        "list_resources",
        staticmethod(lambda disaster_type="", resource_type="", search="": []),
    )

    # Select Nepali once via POST /set-language
    resp = client.post("/set-language", data={"lang": "ne", "next": "/dashboard"})
    assert resp.status_code == 302

    # Navigate across multiple pages and verify Nepali renders everywhere
    for path, expected_snippet in (
        ("/dashboard", "आपतकालीन सञ्चालन सारांश"),
        ("/guides", "पूर्वतयारी स्रोतहरू"),
        ("/security", "सुरक्षा र डेटा गोपनीयता"),
        ("/map", "नजिकका आपतकालीन सेवाहरू खोज्नुहोस्"),
        ("/report/sos", "SOS पठाउनुहोस्"),
    ):
        page = client.get(path)
        assert page.status_code == 200
        html = page.data.decode("utf-8")
        assert re.search(r'<html\b[^>]*\blang="ne"', html)
        assert "ड्यासबोर्ड" in html
        assert "लगआउट" in html
        assert expected_snippet in html

    # Even if session['lang'] is cleared, cookie restores Nepali across pages
    with client.session_transaction() as sess:
        sess.pop("lang", None)

    dash_after_clear = client.get("/dashboard")
    assert dash_after_clear.status_code == 200
    assert re.search(
        r'<html\b[^>]*\blang="ne"', dash_after_clear.data.decode("utf-8")
    )

    # Switch back to English and verify across pages
    client.get("/language/en?next=/dashboard")
    for path, expected_snippet in (
        ("/dashboard", "Emergency Operations Overview"),
        ("/guides", "Preparedness Resources"),
        ("/security", "Security &amp; data privacy"),
    ):
        page = client.get(path)
        assert page.status_code == 200
        html = page.data.decode("utf-8")
        assert re.search(r'<html\b[^>]*\blang="en"', html)
        assert expected_snippet in html


def test_language_persists_across_login_and_logout(client, monkeypatch):
    saved_db_lang = {"lang": "en"}
    fake_user = {
        "id": 99,
        "full_name": "Bikash Thapa",
        "email": "bikash@example.com",
        "phone": "9800000099",
        "role": "user",
        "is_verified": 1,
        "locked_until": None,
        "password_hash": User.hash_password("Pass@123"),
        "preferred_language": "en",
    }

    monkeypatch.setattr(User, "find_by_identity", staticmethod(lambda _id: fake_user))
    monkeypatch.setattr(User, "find_by_id", staticmethod(lambda _uid: fake_user))
    monkeypatch.setattr(User, "reset_failed_logins", staticmethod(lambda _uid: None))

    def _update_lang(_uid, lang):
        saved_db_lang["lang"] = lang
        fake_user["preferred_language"] = lang
        return True

    monkeypatch.setattr(User, "update_preferred_language", staticmethod(_update_lang))
    monkeypatch.setattr(
        User, "get_preferred_language", staticmethod(lambda _uid: saved_db_lang["lang"])
    )

    # 1. User selects Nepali on the login page before signing in
    login_page = client.get("/login?lang=ne")
    assert login_page.status_code == 200
    login_html = login_page.data.decode("utf-8")
    assert re.search(r'<html\b[^>]*\blang="ne"', login_html)
    assert "data-lang-switcher" in login_html
    assert "स्वागत छ" in login_html

    # 2. User logs in -> session.clear() inside LoginView must preserve Nepali & save to user profile
    login_resp = client.post(
        "/login",
        data={"identity": "bikash@example.com", "password": "Pass@123"},
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    dash_html = login_resp.data.decode("utf-8")
    assert re.search(r'<html\b[^>]*\blang="ne"', dash_html)
    assert "आपतकालीन सञ्चालन सारांश" in dash_html
    assert saved_db_lang["lang"] == "ne"

    # 3. User logs out -> language preference persists on login page
    logout_resp = client.post("/logout", follow_redirects=True)
    assert logout_resp.status_code == 200
    assert re.search(
        r'<html\b[^>]*\blang="ne"', logout_resp.data.decode("utf-8")
    )

    # 4. On a fresh client with only DB preference set to 'ne', login restores Nepali
    fresh_client = client.application.test_client()
    fresh_login = fresh_client.post(
        "/login",
        data={"identity": "bikash@example.com", "password": "Pass@123"},
        follow_redirects=True,
    )
    assert fresh_login.status_code == 200
    assert re.search(
        r'<html\b[^>]*\blang="ne"', fresh_login.data.decode("utf-8")
    )
