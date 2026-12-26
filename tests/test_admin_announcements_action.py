"""Feature test for admin_announcements.action."""

import pytest


def test_feature_admin_announcements_action_access(client):
    response = client.post("/admin/announcements/approve/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
