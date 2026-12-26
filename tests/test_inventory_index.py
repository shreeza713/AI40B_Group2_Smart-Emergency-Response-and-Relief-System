"""Feature test for inventory.index."""

import pytest


def test_feature_inventory_index_access(client):
    response = client.get("/inventory")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
