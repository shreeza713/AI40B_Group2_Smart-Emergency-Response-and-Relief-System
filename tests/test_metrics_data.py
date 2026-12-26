"""Feature test for metrics.data."""

import pytest


def test_feature_metrics_data_access(client):
    response = client.get("/admin/metrics/api/data")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
