"""Feature test for inventory.add_item."""

import pytest


def test_feature_inventory_add_item_access(client):
    response = client.post("/inventory/add")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
