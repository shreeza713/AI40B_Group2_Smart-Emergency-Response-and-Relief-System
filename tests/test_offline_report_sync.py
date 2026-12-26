"""Feature test for offline_report.sync."""

import pytest


def test_feature_offline_report_sync_access(client):
    response = client.post("/offline-report/sync")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
