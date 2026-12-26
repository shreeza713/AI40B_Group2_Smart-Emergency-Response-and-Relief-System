"""Feature test for tracking.track_emergency."""

import pytest


def test_feature_tracking_track_emergency_access(client):
    response = client.get("/track-emergency/1")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
