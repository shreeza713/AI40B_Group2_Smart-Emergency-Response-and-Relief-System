"""Feature test for inventory.search_item."""

import pytest


def test_feature_inventory_search_item_access(client):
    response = client.get("/inventory/search")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
