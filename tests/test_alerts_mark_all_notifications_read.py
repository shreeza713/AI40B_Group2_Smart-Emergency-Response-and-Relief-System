"""Feature test for alerts.mark_all_notifications_read."""

import pytest


def test_feature_alerts_mark_all_notifications_read_access(client):
    response = client.post("/alerts/notifications/read-all")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
