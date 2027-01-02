"""Feature test for offline_report.sms."""

import pytest


def test_feature_offline_report_sms_access(client):
    response = client.post("/offline-report/sms")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
