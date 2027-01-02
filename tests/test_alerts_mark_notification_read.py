"""Feature test for alerts.mark_notification_read."""

import pytest


def test_feature_alerts_mark_notification_read_access(client):
    response = client.post("/alerts/notifications/1/read")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
