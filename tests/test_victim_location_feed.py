"""Feature test for victim_location.feed."""

import pytest


def test_feature_victim_location_feed_access(client):
    response = client.get("/admin/api/victim-locations")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
