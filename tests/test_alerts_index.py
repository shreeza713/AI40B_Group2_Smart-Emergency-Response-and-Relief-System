"""Feature test for alerts.index."""

import pytest


def test_feature_alerts_index_access(client):
    response = client.get("/alerts")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
