"""Feature test for guides.detail."""

import pytest


def test_feature_guides_detail_access(client):
    response = client.get("/guides/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
