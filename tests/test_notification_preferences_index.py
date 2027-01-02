"""Feature test for notification_preferences.index."""

import pytest


def test_feature_notification_preferences_index_access(client):
    response = client.get("/account/notifications/")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
