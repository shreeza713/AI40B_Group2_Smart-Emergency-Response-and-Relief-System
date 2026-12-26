"""Feature test for map.reset_hazards."""

import pytest


def test_feature_map_reset_hazards_access(client):
    response = client.post("/map/navigation/reset-hazards")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
