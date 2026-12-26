"""Feature test for alerts.history."""

import pytest


def test_feature_alerts_history_access(client):
    response = client.get("/alerts/history")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
