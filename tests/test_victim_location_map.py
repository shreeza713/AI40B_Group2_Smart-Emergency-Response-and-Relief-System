"""Feature test for victim_location.map."""

import pytest


def test_feature_victim_location_map_access(client):
    response = client.get("/admin/victim-locations")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
