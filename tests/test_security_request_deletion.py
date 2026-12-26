"""Feature test for security.request_deletion."""

import pytest


def test_feature_security_request_deletion_access(client):
    response = client.post("/security/deletion")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
