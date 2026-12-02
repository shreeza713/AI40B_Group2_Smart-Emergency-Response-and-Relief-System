import pytest

from app import create_app
from app.services import security_service


@pytest.fixture()
def app():
    application = create_app("testing")
    yield application


@pytest.fixture()
def client(app):
    # Reset mutable in-memory state before each test
    for item in security_service.CONSENTS:
        item["enabled"] = False
    security_service.DELETION_REQUEST.update(
        {"requested": False, "reason": None, "updated_at": None}
    )
    return app.test_client()
