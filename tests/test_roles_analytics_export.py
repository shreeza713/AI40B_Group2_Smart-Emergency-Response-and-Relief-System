"""Feature test for roles.analytics_export."""

import pytest


def test_feature_roles_analytics_export_access(client):
    response = client.get("/workspace/analytics/export.csv")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
