import pytest

from app import create_app
from app.utils import safety_data, security_data, sos_data


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app, tmp_path):
    app.config["INCIDENT_MESSAGES_FILE"] = str(
        tmp_path / "incident_messages.json"
    )
    for item in security_data.CONSENTS:
        item["enabled"] = False
    security_data.DELETION_REQUEST.update(
        {"requested": False, "reason": None, "updated_at": None}
    )
    sos_data.ALERTS.clear()
    safety_data.checkins.clear()
    safety_data.emergency_contacts.clear()
    safety_data.notifications.clear()
    safety_data.help_requests.clear()
    return app.test_client()
