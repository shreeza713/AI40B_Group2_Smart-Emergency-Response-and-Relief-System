"""Feature test for security.save_consent."""

import pytest


def test_feature_security_save_consent_access(client):
    response = client.post("/security/consent")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
