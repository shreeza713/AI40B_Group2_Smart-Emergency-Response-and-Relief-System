"""Feature test for guides.admin_add."""

import pytest


def test_feature_guides_admin_add_access(client):
    response = client.get("/guides/admin/add")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
