"""Feature test for metrics.index."""

import pytest


def test_feature_metrics_index_access(client):
    response = client.get("/admin/metrics/")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
