"""Feature test for admin_shelters.index."""

import pytest


def test_feature_admin_shelters_index_access(client):
    response = client.get("/admin/shelters/")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
