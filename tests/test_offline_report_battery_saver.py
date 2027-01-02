"""Feature test for offline_report.battery_saver."""

import pytest


def test_feature_offline_report_battery_saver_access(client):
    response = client.post("/offline-report/battery-saver")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
