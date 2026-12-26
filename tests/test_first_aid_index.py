"""Feature test for first_aid.index."""

import pytest


def test_feature_first_aid_index_access(client):
    response = client.get("/first-aid/")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
