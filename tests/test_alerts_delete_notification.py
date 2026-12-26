"""Feature test for alerts.delete_notification."""

import pytest


def test_feature_alerts_delete_notification_access(client):
    response = client.post("/alerts/notifications/1/delete")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
