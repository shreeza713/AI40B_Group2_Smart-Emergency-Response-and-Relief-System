import pytest

from app import create_app
from app.models.incidentmessagemodel import IncidentMessageModel
from app.utils import safety_data, security_data, sos_data


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app):
    with app.app_context():
        IncidentMessageModel.clear()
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
