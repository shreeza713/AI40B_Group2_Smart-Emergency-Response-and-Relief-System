
import pytest
from unittest.mock import MagicMock, patch

from app.controllers.responderscontroller import RespondersController


def _fake_request(values):
    """Return a fake Flask request whose form.get behaves like werkzeug's."""
    request_mock = MagicMock()

    def form_get(key, default=None, type=None):
        value = values.get(key, default)
        if value is not None and type is not None:
            value = type(value)
        return value

    request_mock.form.get.side_effect = form_get
    return request_mock


class TestRespondersController:

    # Test 1: Calculate distance between two locations
    def test_calculate_distance(self):
        distance = RespondersController.calculate_distance(
            27.7172, 85.3240,
            27.7000, 85.3330
        )

        assert distance > 0
        assert distance < 5

    # Test 2: Same location should return zero
    def test_same_location_distance(self):
        distance = RespondersController.calculate_distance(
            27.7172, 85.3240,
            27.7172, 85.3240
        )

        assert distance == 0

    # Test 3: Get responder recommendations
    @patch("app.controllers.responderscontroller.AssignmentModel.get_active_workload")
    @patch("app.controllers.responderscontroller.ResponderModel.get_available")
    def test_get_recommendations(self, mock_available, mock_workload):

        mock_available.return_value = [
            {
                "id": 1,
                "name": "Ram",
                "lat": 27.7180,
                "lon": 85.3250,
                "skill_codes": ["medical"]
            },
            {
                "id": 2,
                "name": "Shyam",
                "lat": 27.7200,
                "lon": 85.3260,
                "skill_codes": ["fire"]
            }
        ]

        mock_workload.return_value = 1

        incident, recommendations = (
            RespondersController.get_recommendations()
        )

        assert incident["type"] == "Medical Emergency"
        assert len(recommendations) == 1
        assert recommendations[0]["id"] == 1
        assert recommendations[0]["workload"] == 1

    # Test 4: Index page
    @patch("app.controllers.responderscontroller.render_template")
    @patch("app.controllers.responderscontroller.AssignmentModel.get_all")
    @patch("app.controllers.responderscontroller.RespondersController.get_recommendations")
    def test_index(self, mock_recommendations, mock_assignments, mock_render):

        mock_recommendations.return_value = (
            {"id": 1, "type": "Medical Emergency"},
            [{"id": 1, "name": "Ram"}]
        )

        mock_assignments.return_value = []

        RespondersController.index()

        mock_render.assert_called_once_with(
            "responders.html",
            incident={"id": 1, "type": "Medical Emergency"},
            recommendations=[{"id": 1, "name": "Ram"}],
            assignments=[]
        )

    # Test 5: Assign responder successfully
    @patch("app.controllers.responderscontroller.AssignmentModel.create")
    @patch("app.controllers.responderscontroller.AssignmentModel.get_all")
    @patch("app.controllers.responderscontroller.ResponderModel.get_by_id")
    @patch("app.controllers.responderscontroller.RespondersController.get_recommendations")
    @patch("app.controllers.responderscontroller.flash")
    @patch("app.controllers.responderscontroller.redirect")
    @patch("app.controllers.responderscontroller.url_for")
    def test_assign_success(
        self, mock_url, mock_redirect, mock_flash,
        mock_recommendations, mock_responder, mock_assignments,
        mock_create
    ):

        responder = {"id": 1, "name": "Ram"}

        mock_responder.return_value = responder

        mock_recommendations.return_value = (
            {"id": 1},
            [{"id": 1}]
        )

        mock_assignments.return_value = []

        with patch(
            "app.controllers.responderscontroller.request",
            _fake_request({"responder_id": "1"}),
        ):
            RespondersController.assign()

        mock_create.assert_called_once_with(1, responder)
        mock_flash.assert_called_once_with(
            "Responder assigned successfully!", "success"
        )

    # Test 6: Reject unavailable responder
    @patch("app.controllers.responderscontroller.ResponderModel.get_by_id")
    @patch("app.controllers.responderscontroller.RespondersController.get_recommendations")
    @patch("app.controllers.responderscontroller.flash")
    @patch("app.controllers.responderscontroller.redirect")
    @patch("app.controllers.responderscontroller.url_for")
    def test_assign_unavailable(
        self, mock_url, mock_redirect, mock_flash,
        mock_recommendations, mock_responder
    ):

        mock_responder.return_value = None

        mock_recommendations.return_value = (
            {"id": 1}, []
        )

        with patch(
            "app.controllers.responderscontroller.request",
            _fake_request({"responder_id": "1"}),
        ):
            RespondersController.assign()

        mock_flash.assert_called_once_with(
            "Responder is unavailable or unsuitable.", "error"
        )

    # Test 7: Prevent duplicate assignment
    @patch("app.controllers.responderscontroller.AssignmentModel.create")
    @patch("app.controllers.responderscontroller.AssignmentModel.get_all")
    @patch("app.controllers.responderscontroller.ResponderModel.get_by_id")
    @patch("app.controllers.responderscontroller.RespondersController.get_recommendations")
    @patch("app.controllers.responderscontroller.flash")
    @patch("app.controllers.responderscontroller.redirect")
    @patch("app.controllers.responderscontroller.url_for")
    def test_duplicate_assignment(
        self, mock_url, mock_redirect, mock_flash,
        mock_recommendations, mock_responder,
        mock_assignments, mock_create
    ):

        mock_responder.return_value = {"id": 1}

        mock_recommendations.return_value = (
            {"id": 1},
            [{"id": 1}]
        )

        mock_assignments.return_value = [
            {
                "responder_id": 1,
                "incident_id": 1,
                "status": "Pending"
            }
        ]

        with patch(
            "app.controllers.responderscontroller.request",
            _fake_request({"responder_id": "1"}),
        ):
            RespondersController.assign()

        mock_flash.assert_called_once_with(
            "Responder already assigned to this incident.", "error"
        )

        mock_create.assert_not_called()

    # Test 8: Accept assignment
    @patch("app.controllers.responderscontroller.AssignmentModel.update")
    @patch("app.controllers.responderscontroller.flash")
    @patch("app.controllers.responderscontroller.redirect")
    @patch("app.controllers.responderscontroller.url_for")
    def test_accept_assignment(
        self, mock_url, mock_redirect,
        mock_flash, mock_update
    ):

        mock_update.return_value = True

        with patch(
            "app.controllers.responderscontroller.request",
            _fake_request({"decision": "accept"}),
        ):
            RespondersController.respond(1)

        mock_update.assert_called_once_with(1, "Accepted")

        mock_flash.assert_called_once_with(
            "Assignment accepted!", "success"
        )

    # Test 9: Decline assignment
    @patch("app.controllers.responderscontroller.AssignmentModel.update")
    @patch("app.controllers.responderscontroller.flash")
    @patch("app.controllers.responderscontroller.redirect")
    @patch("app.controllers.responderscontroller.url_for")
    def test_decline_assignment(
        self, mock_url, mock_redirect,
        mock_flash, mock_update
    ):

        mock_update.return_value = True

        with patch(
            "app.controllers.responderscontroller.request",
            _fake_request({"decision": "decline"}),
        ):
            RespondersController.respond(1)

        mock_update.assert_called_once_with(1, "Declined")

        mock_flash.assert_called_once_with(
            "Assignment declined!", "success"
        )

    # Test 10: Invalid assignment decision
    @patch("app.controllers.responderscontroller.flash")
    @patch("app.controllers.responderscontroller.redirect")
    @patch("app.controllers.responderscontroller.url_for")
    def test_invalid_decision(
        self, mock_url, mock_redirect, mock_flash
    ):

        with patch(
            "app.controllers.responderscontroller.request",
            _fake_request({}),
        ):
            RespondersController.respond(1)

        mock_flash.assert_called_once_with(
            "Invalid decision.", "error"
        )

    # Test 11: Assignment update failure
    @patch("app.controllers.responderscontroller.AssignmentModel.update")
    @patch("app.controllers.responderscontroller.flash")
    @patch("app.controllers.responderscontroller.redirect")
    @patch("app.controllers.responderscontroller.url_for")
    def test_assignment_update_failure(
        self, mock_url, mock_redirect,
        mock_flash, mock_update
    ):

        mock_update.return_value = False

        with patch(
            "app.controllers.responderscontroller.request",
            _fake_request({"decision": "accept"}),
        ):
            RespondersController.respond(1)

        mock_flash.assert_called_once_with(
            "Unable to update assignment.", "error"
        )


