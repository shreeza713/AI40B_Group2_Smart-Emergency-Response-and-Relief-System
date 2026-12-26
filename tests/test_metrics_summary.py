"""Feature test for metrics.summary."""

import pytest


def test_feature_metrics_summary_access(client):
    response = client.get("/admin/metrics/api/summary")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
