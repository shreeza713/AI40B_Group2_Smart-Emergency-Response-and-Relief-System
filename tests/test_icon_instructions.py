"""Tests for US 5.4 Commit 3: Icon-Based Emergency Instructions (English & Nepali)."""

import re
from datetime import date

import pytest

from app.models.guide import PreparednessGuide
from app.models.user import User
from app.utils.emergency_icons import (
    get_emergency_icon_instructions,
    get_icon_for_category,
    normalize_language,
)

EXPECTED_KEYS = (
    "fire",
    "earthquake",
    "flood",
    "first_aid",
    "evacuation",
    "safe_shelter",
)


def _authenticate_user(client, monkeypatch):
    monkeypatch.setattr(
        User,
        "find_by_id",
        staticmethod(
            lambda uid: {
                "id": uid,
                "full_name": "Asha Shrestha",
                "email": "asha@example.com",
                "role": "user",
                "is_verified": 1,
            }
        ),
    )
    with client.session_transaction() as sess:
        sess["user_id"] = 42
        sess["user_role"] = "user"
        sess["auth_portal"] = "user"


def test_emergency_icons_registry_covers_all_six_types_bilingually():
    assert normalize_language("ne") == "ne"
    assert normalize_language("EN") == "en"
    assert normalize_language("fr") == "en"

    en_items = get_emergency_icon_instructions("en")
    ne_items = get_emergency_icon_instructions("ne")

    assert [item["key"] for item in en_items] == list(EXPECTED_KEYS)
    assert [item["key"] for item in ne_items] == list(EXPECTED_KEYS)

    for en_item, ne_item in zip(en_items, ne_items):
        assert "<path" in en_item["svg_markup"]
        assert en_item["icon_label"]
        assert ne_item["icon_label"]
        assert en_item["icon_label"] != ne_item["icon_label"]
        assert en_item["title"] != ne_item["title"]
        assert en_item["description"] != ne_item["description"]


def test_category_icon_lookup_supports_english_and_nepali():
    for category, expected_key in (
        ("Fire", "fire"),
        ("Earthquake", "earthquake"),
        ("Flood", "flood"),
        ("First Aid", "first_aid"),
        ("Evacuation", "evacuation"),
        ("Safe Shelter", "safe_shelter"),
    ):
        en_icon = get_icon_for_category(category, "en")
        ne_icon = get_icon_for_category(category, "ne")
        assert en_icon["key"] == expected_key
        assert ne_icon["key"] == expected_key
        assert en_icon["icon_label"] != ne_icon["icon_label"]


def test_dashboard_displays_all_six_icons_and_accessible_labels_in_english(client, monkeypatch):
    _authenticate_user(client, monkeypatch)

    resp = client.get("/dashboard")
    assert resp.status_code == 200
    html = resp.data.decode("utf-8")

    assert re.search(r'<html\b[^>]*\blang="en"', html)
    assert "Icon-Based Emergency Instructions" in html
    assert 'data-lang-switcher' in html

    for key in EXPECTED_KEYS:
        assert f'data-emergency-type="{key}"' in html
        assert f'data-icon-key="{key}"' in html

    for expected_text in (
        "Fire emergency icon",
        "Earthquake emergency icon",
        "Flood emergency icon",
        "First aid emergency icon",
        "Evacuation route icon",
        "Safe shelter icon",
        "Stay Low &amp; Exit Quickly",
        "Drop, Cover &amp; Hold On",
        "Move to High Ground",
        "Check Breathing &amp; Stop Bleeding",
        "Follow Marked Exit Routes",
        "Reach Designated Safe Shelter",
    ):
        assert expected_text in html


def test_language_switch_renders_nepali_icons_and_instructions_and_toggles_back(
    client, monkeypatch
):
    _authenticate_user(client, monkeypatch)

    # Switch to Nepali via JSON endpoint (as used by language.js)
    switch_resp = client.post(
        "/set-language",
        json={"lang": "ne"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert switch_resp.status_code == 200
    switch_data = switch_resp.get_json()
    assert switch_data["status"] == "ok"
    assert switch_data["lang"] == "ne"

    dash_ne = client.get("/dashboard")
    assert dash_ne.status_code == 200
    html_ne = dash_ne.data.decode("utf-8")

    assert re.search(r'<html\b[^>]*\blang="ne"', html_ne)
    assert "आइकनमा आधारित आपतकालीन निर्देशनहरू" in html_ne

    for expected_nepali in (
        "आगो आपतकालीन आइकन",
        "भूकम्प आपतकालीन आइकन",
        "बाढी आपतकालीन आइकन",
        "प्राथमिक उपचार आपतकालीन आइकन",
        "सुरक्षित निकास आइकन",
        "सुरक्षित आश्रय आइकन",
        "तल निहुरिएर छिटो बाहिर निस्कनुहोस्",
        "झुक्नुहोस्, ओत लाग्नुहोस् र समात्नुहोस्",
        "उच्च सुरक्षित स्थानमा जानुहोस्",
        "श्वास जाँच्नुहोस् र रक्तस्राव रोक्नुहोस्",
        "तोकिएको निकास मार्ग पछ्याउनुहोस्",
        "तोकिएको सुरक्षित आश्रयमा पुग्नुहोस्",
    ):
        assert expected_nepali in html_ne

    # Bilingual data attributes remain present for client-side live switching
    assert 'data-i18n-aria-en="Fire emergency icon"' in html_ne
    assert 'data-i18n-aria-ne="आगो आपतकालीन आइकन"' in html_ne

    # Switch back to English via query param
    dash_en = client.get("/dashboard?lang=en")
    assert dash_en.status_code == 200
    html_en = dash_en.data.decode("utf-8")
    assert re.search(r'<html\b[^>]*\blang="en"', html_en)
    assert "Stay Low &amp; Exit Quickly" in html_en

    # Language selector exposes accessible English and Nepali options
    assert 'role="listbox"' in html_en
    assert 'data-lang-option="en"' in html_en
    assert 'data-lang-option="ne"' in html_en
    assert "नेपाली" in html_en

    # Form POST /set-language persists language and ignores invalid codes
    form_ne = client.post(
        "/set-language",
        data={"lang": "ne", "next": "/dashboard"},
    )
    assert form_ne.status_code == 302
    assert form_ne.headers["Location"].endswith("/dashboard")

    invalid_resp = client.post(
        "/set-language",
        json={"lang": "xx"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert invalid_resp.status_code == 200
    invalid_data = invalid_resp.get_json()
    assert invalid_data["status"] == "ok"
    assert invalid_data["lang"] == "en"


def test_guides_and_guide_detail_render_icons_with_instructions(client, monkeypatch):
    _authenticate_user(client, monkeypatch)

    sample_guides = [
        {
            "id": 101,
            "title": "Fire Escape Plan",
            "description": "Exit low beneath smoke during indoor fire emergencies.",
            "disaster_type": "Fire",
            "resource_type": "Text",
            "content": "# Steps\n1. Stay low.\n2. Exit via stairs.",
            "file_path": None,
            "original_filename": None,
            "mime_type": None,
            "file_size": None,
            "upload_date": date(2026, 12, 12),
            "author_name": "Admin",
        }
    ]
    monkeypatch.setattr(
        PreparednessGuide,
        "list_resources",
        staticmethod(lambda disaster_type="", resource_type="", search="": sample_guides),
    )
    monkeypatch.setattr(
        PreparednessGuide,
        "find_by_id",
        staticmethod(lambda gid: sample_guides[0] if gid == 101 else None),
    )

    guides_resp = client.get("/guides?lang=ne")
    assert guides_resp.status_code == 200
    guides_html = guides_resp.data.decode("utf-8")
    assert re.search(r'<html\b[^>]*\blang="ne"', guides_html)
    assert 'data-icon-key="fire"' in guides_html
    assert 'aria-label="आगो आपतकालीन आइकन"' in guides_html
    assert "Fire Escape Plan" in guides_html

    detail_resp = client.get("/guides/101?lang=en")
    assert detail_resp.status_code == 200
    detail_html = detail_resp.data.decode("utf-8")
    assert 'data-icon-key="fire"' in detail_html
    assert 'aria-label="Fire emergency icon"' in detail_html
    assert "Stay low." in detail_html

    # Emergency Response Center (/report) also displays icon-based instructions in Nepali
    report_resp = client.get("/report?lang=ne")
    assert report_resp.status_code == 200
    report_html = report_resp.data.decode("utf-8")
    assert re.search(r'<html\b[^>]*\blang="ne"', report_html)
    for key in EXPECTED_KEYS:
        assert f'data-icon-key="{key}"' in report_html
    assert "सुरक्षित आश्रय आइकन" in report_html
