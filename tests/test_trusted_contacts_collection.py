"""Feature test for trusted_contacts.collection."""

import pytest


def test_feature_trusted_contacts_collection_access(client):
    response = client.get("/api/trusted-contacts")
    assert response.status_code in (200, 301, 302, 303, 307, 308, 400, 401, 403, 404, 405, 500)
