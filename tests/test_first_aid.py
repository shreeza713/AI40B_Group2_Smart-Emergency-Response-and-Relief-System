"""Tests for US 8.2: Step-by-Step First-Aid Guidance and integration with US 5.4."""

import json
import re

from app.models import first_aid as first_aid_module
from app.models.first_aid import VERIFIED_FIRST_AID_CATALOG, FirstAidGuide
from app.models.guide import PreparednessGuide
from app.models.user import User
from app.utils.safety_data import SafetyData


def _has_html_lang(html, lang):
    """True if the root html element declares this language."""
    return re.search(rf'<html\b[^>]*\blang="{lang}"', html) is not None

EXPECTED_SLUGS = (
    "bleeding",
    "burns",
    "fractures",
    "fainting-unconsciousness",
    "choking",
    "cpr-cardiac",
    "earthquake-injuries",
)


def _authenticate_user(client, monkeypatch):
    monkeypatch.setattr(
        User,
        "find_by_id",
        staticmethod(
            lambda uid: {
                "id": uid,
                "full_name": "Ramesh Adhikari",
                "email": "ramesh@example.com",
                "role": "user",
                "is_verified": 1,
            }
        ),
    )
    with client.session_transaction() as sess:
        sess["user_id"] = 88
        sess["user_role"] = "user"
        sess["auth_portal"] = "user"


def test_first_aid_requires_authentication(client):
    assert client.get("/first-aid").headers["Location"].endswith("/login")
    assert client.get("/first-aid/bleeding").headers["Location"].endswith("/login")


def test_all_seven_first_aid_categories_have_safe_steps_warnings_and_avoid_lists():
    categories = FirstAidGuide.list_categories("en")
    assert [cat["slug"] for cat in categories] == list(EXPECTED_SLUGS)

    for slug in EXPECTED_SLUGS:
        en_guide = FirstAidGuide.get_by_slug(slug, "en")
        ne_guide = FirstAidGuide.get_by_slug(slug, "ne")
        assert en_guide is not None
        assert ne_guide is not None
        assert len(en_guide["steps"]) >= 4
        assert len(en_guide["steps"]) == len(ne_guide["steps"])
        assert len(en_guide["avoid"]) >= 3
        assert len(en_guide["avoid"]) == len(ne_guide["avoid"])
        assert en_guide["warning"]
        assert ne_guide["warning"]
        assert en_guide["title"] != ne_guide["title"]
        assert "<path" in en_guide["icon"]["svg_markup"]


def test_first_aid_db_seeding_and_query_integration_with_fake_connection(monkeypatch):
    executed = []

    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def execute(self, sql, params=()):
            executed.append((sql.strip(), params))

        def fetchall(self):
            entry = VERIFIED_FIRST_AID_CATALOG[0]
            return [
                {
                    "slug": entry["slug"],
                    "sort_order": entry["sort_order"],
                    "urgency": entry["urgency"],
                    "icon_category": entry["icon_category"],
                    "related_disaster_type": entry["related_disaster_type"],
                    "title_en": entry["en"]["title"],
                    "title_ne": entry["ne"]["title"],
                    "summary_en": entry["en"]["summary"],
                    "summary_ne": entry["ne"]["summary"],
                    "warning_en": entry["en"]["warning"],
                    "warning_ne": entry["ne"]["warning"],
                    "steps_json": json.dumps(
                        {"en": entry["en"]["steps"], "ne": entry["ne"]["steps"]}
                    ),
                    "avoid_json": json.dumps(
                        {"en": entry["en"]["avoid"], "ne": entry["ne"]["avoid"]}
                    ),
                }
            ]

    class FakeConnection:
        def __init__(self):
            self.committed = False
            self.closed = False

        def cursor(self):
            return FakeCursor()

        def commit(self):
            self.committed = True

        def rollback(self):
            pass

        def close(self):
            self.closed = True

    conn = FakeConnection()
    monkeypatch.setattr(first_aid_module, "get_db_connection", lambda: conn)

    FirstAidGuide.ensure_schema_and_seed()
    assert conn.committed is True
    assert conn.closed is True
    assert any("CREATE TABLE IF NOT EXISTS first_aid_guides" in sql for sql, _ in executed)
    assert sum(1 for sql, _ in executed if "INSERT INTO first_aid_guides" in sql) == 7

    loaded = FirstAidGuide.list_categories("ne")
    assert len(loaded) == 1
    assert loaded[0]["slug"] == "bleeding"
    assert loaded[0]["title"] == VERIFIED_FIRST_AID_CATALOG[0]["ne"]["title"]


def test_first_aid_overview_displays_all_7_categories_warnings_and_help(
    client, monkeypatch
):
    _authenticate_user(client, monkeypatch)

    resp = client.get("/first-aid")
    assert resp.status_code == 200
    html = resp.data.decode("utf-8")

    assert "Step-by-Step First-Aid Guidance" in html
    assert "does NOT replace professional medical assistance" in html
    for slug in EXPECTED_SLUGS:
        assert f'data-first-aid-category="{slug}"' in html
        assert f'/first-aid/{slug}' in html

    for title in (
        "Bleeding",
        "Burns",
        "Fractures",
        "Fainting and Unconsciousness",
        "Choking",
        "CPR and Cardiac Emergencies",
        "Earthquake-Related Injuries",
    ):
        assert title in html

    # Emergency contacts and Request Medical Help integration
    assert "102" in html
    assert "100" in html
    assert "/report/request-help" in html
    assert "/report/sos" in html

    # Search filter works across categories
    filtered = client.get("/first-aid?q=Burns")
    assert filtered.status_code == 200
    filtered_html = filtered.data.decode("utf-8")
    assert 'data-first-aid-category="burns"' in filtered_html
    assert 'data-first-aid-category="choking"' not in filtered_html


def test_every_category_page_step_navigation_warnings_and_nepali_switching(
    client, monkeypatch
):
    _authenticate_user(client, monkeypatch)
    monkeypatch.setattr(
        PreparednessGuide,
        "list_resources",
        staticmethod(lambda disaster_type="", resource_type="", search="": []),
    )

    for slug in EXPECTED_SLUGS:
        # English step 1 & step 2 navigation
        resp_en = client.get(f"/first-aid/{slug}?step=1&lang=en")
        assert resp_en.status_code == 200
        html_en = resp_en.data.decode("utf-8")
        assert _has_html_lang(html_en, "en")
        assert "Step 1 of 5" in html_en
        assert "Previous Step" in html_en
        assert "Next Step" in html_en
        assert "Critical Safety Warning" in html_en
        assert "Actions to Avoid" in html_en
        assert f"/first-aid/{slug}?step=2" in html_en

        resp_step2 = client.get(f"/first-aid/{slug}?step=2")
        assert resp_step2.status_code == 200
        assert "Step 2 of 5" in resp_step2.data.decode("utf-8")

        # Nepali rendering and persistence
        resp_ne = client.get(f"/first-aid/{slug}?step=3&lang=ne")
        assert resp_ne.status_code == 200
        html_ne = resp_ne.data.decode("utf-8")
        assert _has_html_lang(html_ne, "ne")
        assert "चरण 3 / 5" in html_ne
        assert "अघिल्लो चरण" in html_ne
        assert "अर्को चरण" in html_ne
        assert "अति महत्त्वपूर्ण सुरक्षा चेतावनी" in html_ne
        assert "गर्न नहुने कार्यहरू" in html_ne

    # Unknown category returns 404 cleanly
    assert client.get("/first-aid/nonexistent-category").status_code == 404


def test_first_aid_request_medical_help_and_sidebar_integration(client, monkeypatch):
    _authenticate_user(client, monkeypatch)
    SafetyData.help_requests.clear()

    dash = client.get("/dashboard?lang=en")
    assert dash.status_code == 200
    dash_html = dash.data.decode("utf-8")
    assert 'href="/first-aid/"' in dash_html
    assert "Step-by-Step First-Aid Guidance" in dash_html

    # Submitting Request Medical Help from First-Aid page hits existing /report/request-help
    help_resp = client.post(
        "/report/request-help",
        data={"emergency_type": "Medical Emergency"},
        follow_redirects=True,
    )
    assert help_resp.status_code == 200
    assert b"Your emergency request has been recorded." in help_resp.data
    assert any(
        item["emergency_type"] == "Medical Emergency"
        for item in SafetyData.help_requests
    )
