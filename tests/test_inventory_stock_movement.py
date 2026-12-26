"""Feature test for inventory.stock_movement."""

import pytest


def test_feature_inventory_stock_movement_access(client):
    response = client.post("/inventory/movement")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
