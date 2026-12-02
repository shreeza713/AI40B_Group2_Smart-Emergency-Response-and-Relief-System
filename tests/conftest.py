import pytest

from src import create_app
from src.utils import security_data


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app):
    for item in security_data.CONSENTS:
        item["enabled"] = False
    security_data.DELETION_REQUEST.update(
        {"requested": False, "reason": None, "updated_at": None}
    )
    return app.test_client()
