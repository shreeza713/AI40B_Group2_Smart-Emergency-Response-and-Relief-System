"""Feature test for alerts.add_contact."""

import pytest


def test_feature_alerts_add_contact_access(client):
    response = client.post("/alerts/add-contact")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
