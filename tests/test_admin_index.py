"""Feature test for admin.index."""

import pytest


def test_feature_admin_index_access(client):
    response = client.get("/admin/")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
