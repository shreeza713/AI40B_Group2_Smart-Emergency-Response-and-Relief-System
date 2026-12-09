import io
import json

from app.controllers import mapcontroller


def test_nearby_services_returns_closest_location_per_category(client, monkeypatch):
    elements = [
        {
            "lat": 27.72,
            "lon": 85.324,
            "tags": {"amenity": "hospital", "name": "Far Hospital"},
        },
        {
            "center": {"lat": 27.718, "lon": 85.324},
            "tags": {
                "amenity": "hospital",
                "name": "Nearest Hospital",
                "addr:street": "Main Road",
            },
        },
        {
            "lat": 27.719,
            "lon": 85.324,
            "tags": {"social_facility": "shelter", "name": "Valley Shelter"},
        },
        {
            "lat": 27.719,
            "lon": 85.325,
            "tags": {"amenity": "police", "name": "Valley Police"},
        },
        {
            "lat": 27.719,
            "lon": 85.326,
            "tags": {"amenity": "fire_station", "name": "Valley Fire"},
        },
    ]

    def fake_urlopen(upstream_request, timeout):
        assert upstream_request.full_url == mapcontroller.OVERPASS_URLS[0]
        assert timeout == mapcontroller.OVERPASS_TIMEOUT_SECONDS
        return io.BytesIO(json.dumps({"elements": elements}).encode("utf-8"))

    monkeypatch.setattr(mapcontroller, "urlopen", fake_urlopen)
    response = client.post("/map/api/nearby", json={"lat": 27.7172, "lng": 85.324})

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["services"]["hospital"]["name"] == "Nearest Hospital"
    assert payload["services"]["hospital"]["address"] == "Main Road"
    assert payload["services"]["shelter"]["name"] == "Valley Shelter"
    assert payload["services"]["police"]["name"] == "Valley Police"
    assert payload["services"]["fire_station"]["name"] == "Valley Fire"
    assert payload["result_count"] == 5


def test_nearby_services_retries_backup_provider(client, monkeypatch):
    requested_urls = []

    def primary_timeout_then_backup(upstream_request, timeout):
        requested_urls.append(upstream_request.full_url)
        if len(requested_urls) == 1:
            raise TimeoutError("primary timed out")
        return io.BytesIO(json.dumps({"elements": []}).encode("utf-8"))

    monkeypatch.setattr(mapcontroller, "urlopen", primary_timeout_then_backup)
    response = client.post("/map/api/nearby", json={"lat": 27.7172, "lng": 85.324})

    assert response.status_code == 200
    assert requested_urls == list(mapcontroller.OVERPASS_URLS)
    assert response.get_json()["result_count"] == 0


def test_nearby_services_rejects_out_of_range_coordinates(client, monkeypatch):
    def unexpected_urlopen(*args, **kwargs):
        raise AssertionError("Invalid coordinates must not be sent upstream.")

    monkeypatch.setattr(mapcontroller, "urlopen", unexpected_urlopen)
    response = client.post("/map/api/nearby", json={"lat": 91, "lng": 85.324})

    assert response.status_code == 400
    assert "out of range" in response.get_json()["error"]


def test_nearby_services_returns_explicit_error_when_provider_times_out(client, monkeypatch):
    def timeout_urlopen(*args, **kwargs):
        raise TimeoutError("provider timed out")

    monkeypatch.setattr(mapcontroller, "urlopen", timeout_urlopen)
    response = client.post("/map/api/nearby", json={"lat": 27.7172, "lng": 85.324})

    assert response.status_code == 502
    assert "temporarily unavailable" in response.get_json()["error"]


def test_nearby_services_falls_back_to_nominatim(client, monkeypatch):
    calls = []

    def fake_urlopen(upstream_request, timeout):
        calls.append(upstream_request.full_url)
        if "overpass" in upstream_request.full_url:
            raise TimeoutError("overpass unavailable")
        return io.BytesIO(json.dumps([{
            "lat": "27.718",
            "lon": "85.324",
            "name": "Fallback Hospital",
            "display_name": "Main Road, Kathmandu",
        }]).encode("utf-8"))

    monkeypatch.setattr(mapcontroller, "urlopen", fake_urlopen)
    response = client.post("/map/api/nearby", json={"lat": 27.7172, "lng": 85.324})

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["services"]["hospital"]["name"] == "Fallback Hospital"
    assert payload["result_count"] == 4
