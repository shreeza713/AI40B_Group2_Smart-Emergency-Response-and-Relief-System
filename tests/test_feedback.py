"""Tests for response feedback (User Story 10.1)."""

import pytest


def test_feedback_page_requires_login(client):
    response = client.get("/workspace/feedback")
    assert response.status_code in (301, 302, 303, 307, 308)
    assert "login" in (response.headers.get("Location") or "").lower()
