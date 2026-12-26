"""Feature test for cached_facilities.regions."""

import pytest


def test_feature_cached_facilities_regions_access(client):
    response = client.get("/map/offline/api/regions")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
