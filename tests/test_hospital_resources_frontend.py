"""Frontend verification tests for US 6.3: Real-Time Hospital & Resource Availability."""

from app.models.user import User


def _authenticate_user(client, monkeypatch):
    monkeypatch.setattr(
        User,
        "find_by_id",
        staticmethod(
            lambda uid: {
                "id": uid,
                "full_name": "Responder Maya",
                "email": "maya@example.com",
                "role": "user",
                "is_verified": 1,
            }
        ),
    )
    with client.session_transaction() as sess:
        sess["user_id"] = 55
        sess["user_role"] = "user"
        sess["auth_portal"] = "user"


def test_hospital_resources_requires_authentication(client):
    assert client.get("/hospitals").headers["Location"].endswith("/login")
    assert client.get("/hospital-resources").headers["Location"].endswith("/login")


def test_hospital_resources_renders_all_required_sections_and_controls(
    client, monkeypatch
):
    _authenticate_user(client, monkeypatch)

    for path in ("/hospitals", "/hospital-resources"):
        resp = client.get(path)
        assert resp.status_code == 200
        html = resp.data.decode("utf-8")

        # 1. Summary cards & layout integration
        assert "Hospital &amp; Emergency Resource Monitor" in html
        assert 'id="summary-available-beds"' in html
        assert 'id="summary-available-amb"' in html
        assert 'id="summary-total-blood"' in html
        assert 'id="summary-hospital-count"' in html
        assert "hospital_resources.css" in html
        assert "hospital_resources.js" in html

        # 2. Search & filters for hospital name/location, availability, and capacity status
        assert 'id="hr-search-input"' in html
        assert 'id="hr-availability-filter"' in html
        assert 'id="hr-capacity-filter"' in html
        assert 'value="normal"' in html
        assert 'value="high"' in html
        assert 'value="critical"' in html

        # 3. Hospital capacity & bed occupancy progress bars
        assert 'role="progressbar"' in html
        assert "Bir Hospital Trauma Center" in html
        assert "Patan Academy of Health Sciences" in html
        assert "Tribhuvan University Teaching Hospital" in html
        assert "92%" in html
        assert "64%" in html

        # 4. Blood stock for all 8 ABO/Rh blood types with Sufficient / Low / Critical
        for bt in ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"):
            assert f'data-blood-type="{bt}"' in html
        assert "Sufficient" in html
        assert "Low" in html
        assert "Critical" in html

        # 5. Ambulance availability IDs, assigned hospitals, and badges
        assert "AMB-KTM-101" in html
        assert "AMB-PAT-301" in html
        assert "Available" in html
        assert "Dispatched" in html
        assert "Under Maintenance" in html


def test_sidebar_and_dashboard_link_to_hospitals(client, monkeypatch):
    _authenticate_user(client, monkeypatch)

    dash = client.get("/dashboard")
    assert dash.status_code == 200
    html = dash.data.decode("utf-8")
    assert 'href="/hospital-resources"' in html
    assert "Hospitals" in html
