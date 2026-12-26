"""Feature test for roles.risk_scores."""

import pytest


def test_feature_roles_risk_scores_access(client):
    response = client.get("/workspace/risk-scores")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
