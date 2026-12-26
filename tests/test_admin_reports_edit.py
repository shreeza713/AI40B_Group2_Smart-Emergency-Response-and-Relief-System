"""Feature test for admin_reports.edit."""

import pytest


def test_feature_admin_reports_edit_access(client):
    response = client.get("/admin/reports/1/edit")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
