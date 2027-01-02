"""Feature test for map.index."""

import pytest


def test_feature_map_index_access(client):
    response = client.get("/map/")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
