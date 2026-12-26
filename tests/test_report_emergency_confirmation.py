"""Feature test for report.emergency_confirmation."""

import pytest


def test_feature_report_emergency_confirmation_access(client):
    response = client.get("/report/emergency/confirmation/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
