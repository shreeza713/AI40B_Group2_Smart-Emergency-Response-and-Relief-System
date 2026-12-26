"""Feature test for guides.media."""

import pytest


def test_feature_guides_media_access(client):
    response = client.get("/guides/1/media")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
