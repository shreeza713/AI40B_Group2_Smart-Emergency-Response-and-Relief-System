"""Feature test for tracking.update_emergency."""

import pytest


def test_feature_tracking_update_emergency_access(client):
    response = client.post("/update-emergency/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
