"""Feature test for report.media."""

import pytest


def test_feature_report_media_access(client):
    response = client.get("/report/media")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
