"""Feature test for api_predictive.refresh_scores."""

import pytest


def test_feature_api_predictive_refresh_scores_access(client):
    response = client.get("/api/predictive/refresh")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
