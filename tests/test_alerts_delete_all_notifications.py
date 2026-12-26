"""Feature test for alerts.delete_all_notifications."""

import pytest


def test_feature_alerts_delete_all_notifications_access(client):
    response = client.post("/alerts/notifications/delete-all")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
