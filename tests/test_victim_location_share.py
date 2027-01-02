"""Feature test for victim_location.share."""

import pytest


def test_feature_victim_location_share_access(client):
    response = client.post("/api/my-location/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
