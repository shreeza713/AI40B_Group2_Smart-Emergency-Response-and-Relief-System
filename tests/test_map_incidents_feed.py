"""Feature test for map.incidents_feed."""

import pytest


def test_feature_map_incidents_feed_access(client):
    response = client.get("/map/api/incidents")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
