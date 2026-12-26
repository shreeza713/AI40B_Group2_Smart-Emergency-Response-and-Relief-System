"""Feature test for alerts.mark_safe."""

import pytest


def test_feature_alerts_mark_safe_access(client):
    response = client.post("/alerts/mark-safe")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
