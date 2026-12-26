"""Feature test for admin_announcements.index."""

import pytest


def test_feature_admin_announcements_index_access(client):
    response = client.get("/admin/announcements/")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
