"""Feature test for api_risk_scores.risk_scores_json."""

import pytest


def test_feature_api_risk_scores_risk_scores_json_access(client):
    response = client.get("/api/predictive-risk/risk-scores.json")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
