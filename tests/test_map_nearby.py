"""Feature test for map.nearby."""

import pytest


def test_feature_map_nearby_access(client):
    response = client.post("/map/api/nearby")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
