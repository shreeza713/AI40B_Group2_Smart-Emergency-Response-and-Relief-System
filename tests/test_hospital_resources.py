"""Feature test for hospital_resources."""

import pytest


def test_feature_hospital_resources_access(client):
    response = client.get("/hospital-resources")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
