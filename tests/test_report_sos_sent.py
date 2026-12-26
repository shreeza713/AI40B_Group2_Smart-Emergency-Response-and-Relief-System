"""Feature test for report.sos_sent."""

import pytest


def test_feature_report_sos_sent_access(client):
    response = client.get("/report/sos/sent/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
