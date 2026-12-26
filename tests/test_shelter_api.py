import unittest
import uuid
from datetime import datetime, timezone
from unittest.mock import patch

from app import create_app
from app.models.sheltermodel import ShelterModel
from app.models.user import User
from app.utils.db import get_db_connection


class ShelterAvailabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testing=True)
        with cls.app.app_context():
            User.ensure_schema()
            ShelterModel.ensure_schema()

    def setUp(self):
        self.suffix = uuid.uuid4().hex[:8]
        digits = str(int(self.suffix, 16))[:10].ljust(10, "2")
        self.user_email = f"shelter_api_user_{self.suffix}@example.com"
        self.user_pw = "ShelterApi@123"
        self.admin_email = f"shelter_api_admin_{self.suffix}@example.com"
        self.admin_pw = "ShelterAdmin@123"
        self.app.config["ADMIN_EMAIL"] = self.admin_email
        self.app.config["ADMIN_PASSWORD"] = self.admin_pw

        with self.app.app_context():
            User.ensure_admin_account(
                email=self.admin_email,
                full_name=f"Shelter API Admin {self.suffix}",
                password=self.admin_pw,
            )
            self.user_id = User.create(
                full_name=f"Shelter API User {self.suffix}",
                email=self.user_email,
                phone=f"90{digits[:8]}",
                password=self.user_pw,
                role="user",
                is_verified=1,
            )
            self.camp_a_id = self._create_camp(
                f"API Full Camp {self.suffix}",
                "Kathmandu",
                3,
                27.7000,
                85.3100,
                1,
            )
            self.camp_b_id = self._create_camp(
                f"API Nearby Camp {self.suffix}",
                "Lalitpur",
                5,
                27.7010,
                85.3110,
                1,
            )
            self.inactive_id = self._create_camp(
                f"API Inactive Camp {self.suffix}",
                "Bhaktapur",
                4,
                27.7020,
                85.3120,
                0,
            )

    def tearDown(self):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM relief_camps WHERE id IN (%s, %s, %s)",
                        (self.camp_a_id, self.camp_b_id, self.inactive_id),
                    )
                    cursor.execute(
                        "DELETE FROM users WHERE LOWER(TRIM(email)) IN (%s, %s)",
                        (
                            self.admin_email.lower(),
                            self.user_email.lower(),
                        ),
                    )
                conn.commit()
            finally:
                conn.close()

    def _create_camp(self, name, location, capacity, latitude, longitude, active):
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO relief_camps
                        (camp_name, location, capacity, is_active,
                         latitude, longitude)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (name, location, capacity, active, latitude, longitude),
                )
                camp_id = cursor.lastrowid
            conn.commit()
            return camp_id
        finally:
            conn.close()

    def _login_user(self, client):
        response = client.post(
            "/login",
            data={"identity": self.user_email, "password": self.user_pw},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)

    def _login_admin(self, client):
        response = client.post(
            "/admin/login",
            data={"email": self.admin_email, "password": self.admin_pw},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin panel", response.data)

    def _register(self, camp_id, name, count):
        with self.app.app_context():
            ok, message = ShelterModel.register_occupant(
                camp_id, name, "", count, self.user_id
            )
        self.assertTrue(ok, message)

    def _payload_shelter(self, payload, shelter_id):
        return next(
            item for item in payload["shelters"] if item["id"] == shelter_id
        )

    def test_availability_api_requires_authenticated_session(self):
        anonymous = self.app.test_client()
        response = anonymous.get("/shelters/availability")
        self.assertEqual(response.status_code, 401)
        self.assertTrue(response.is_json)
        self.assertEqual(
            response.get_json(),
            {"error": "Please sign in to view shelter availability."},
        )

        client = self.app.test_client()
        self._login_user(client)
        response = client.get("/shelters/availability")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.is_json)
        payload = response.get_json()
        self.assertIn("shelters", payload)
        self.assertIn("summary", payload)
        self.assertIn("updated_at", payload)
        updated_at = datetime.fromisoformat(payload["updated_at"])
        self.assertIsNotNone(updated_at.tzinfo)
        now = datetime.now(timezone.utc)
        self.assertLess(abs((now - updated_at).total_seconds()), 60)

        admin_client = self.app.test_client()
        self._login_admin(admin_client)
        response = admin_client.get("/shelters/availability")
        self.assertEqual(response.status_code, 200)
        invalid_client = self.app.test_client()
        with invalid_client.session_transaction() as session:
            session["user_id"] = 999999999
            session["user_role"] = "user"
            session["auth_portal"] = "user"
        response = invalid_client.get("/shelters/availability")
        self.assertEqual(response.status_code, 401)

    def test_availability_api_returns_active_shelters_and_summary(self):
        client = self.app.test_client()
        self._login_user(client)
        response = client.get("/shelters/availability")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()

        ids = [item["id"] for item in payload["shelters"]]
        self.assertIn(self.camp_a_id, ids)
        self.assertIn(self.camp_b_id, ids)
        self.assertNotIn(self.inactive_id, ids)

        camp = self._payload_shelter(payload, self.camp_a_id)
        self.assertEqual(camp["camp_name"], f"API Full Camp {self.suffix}")
        self.assertEqual(camp["name"], f"API Full Camp {self.suffix}")
        self.assertEqual(camp["location"], "Kathmandu")
        self.assertEqual(camp["address"], "Kathmandu")
        self.assertEqual(camp["capacity"], 3)
        self.assertEqual(camp["occupancy"], 0)
        self.assertEqual(camp["available_beds"], 3)
        self.assertEqual(camp["occupancy_percent"], 0)
        self.assertEqual(camp["status"], "available")
        self.assertAlmostEqual(camp["latitude"], 27.7, places=4)
        self.assertAlmostEqual(camp["longitude"], 85.31, places=4)
        self.assertTrue(camp["is_active"])
        self.assertEqual(camp["alternatives"], [])

        shelters = payload["shelters"]
        self.assertEqual(
            payload["summary"],
            {
                "shelter_count": len(shelters),
                "total_capacity": sum(item["capacity"] for item in shelters),
                "total_occupancy": sum(item["occupancy"] for item in shelters),
                "available_beds": sum(
                    item["available_beds"] for item in shelters
                ),
                "full_shelters": sum(
                    1 for item in shelters if item["status"] == "full"
                ),
            },
        )

    def test_availability_api_full_shelter_suggests_nearest_alternative(self):
        self._register(self.camp_a_id, "Full Family", 3)
        client = self.app.test_client()
        self._login_user(client)

        response = client.get("/shelters/availability")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        camp = self._payload_shelter(payload, self.camp_a_id)

        self.assertEqual(camp["status"], "full")
        self.assertEqual(camp["occupancy"], 3)
        self.assertEqual(camp["available_beds"], 0)
        self.assertEqual(camp["occupancy_percent"], 100)
        self.assertTrue(camp["alternatives"])
        nearest = camp["alternatives"][0]
        self.assertEqual(nearest["id"], self.camp_b_id)
        self.assertEqual(nearest["name"], f"API Nearby Camp {self.suffix}")
        self.assertEqual(nearest["address"], "Lalitpur")
        self.assertEqual(nearest["available_beds"], 5)
        self.assertIsNotNone(nearest["distance_km"])
        self.assertLess(nearest["distance_km"], 1.0)
        self.assertNotIn(
            self.camp_a_id, [item["id"] for item in camp["alternatives"]]
        )
        self.assertNotIn(
            self.inactive_id, [item["id"] for item in camp["alternatives"]]
        )

        active = self._payload_shelter(payload, self.camp_b_id)
        self.assertEqual(active["status"], "available")
        self.assertEqual(active["alternatives"], [])

    def test_availability_api_reflects_registration_and_deregistration(self):
        client = self.app.test_client()
        self._login_user(client)

        before = client.get("/shelters/availability").get_json()
        camp = self._payload_shelter(before, self.camp_a_id)
        self.assertEqual(camp["status"], "available")
        self.assertEqual(camp["alternatives"], [])

        self._register(self.camp_a_id, "New Family", 2)
        during = client.get("/shelters/availability").get_json()
        camp = self._payload_shelter(during, self.camp_a_id)
        self.assertEqual(camp["status"], "available")
        self.assertEqual(camp["occupancy"], 2)
        self.assertEqual(camp["available_beds"], 1)
        self.assertEqual(camp["occupancy_percent"], 67)

        self._register(self.camp_a_id, "Last Person", 1)
        full = client.get("/shelters/availability").get_json()
        camp = self._payload_shelter(full, self.camp_a_id)
        self.assertEqual(camp["status"], "full")
        self.assertEqual(camp["occupancy"], 3)
        self.assertEqual(camp["available_beds"], 0)
        self.assertTrue(camp["alternatives"])

        with self.app.app_context():
            occupants = ShelterModel.list_occupants(self.camp_a_id)
            for occupant in occupants:
                self.assertTrue(
                    ShelterModel.remove_occupant(self.camp_a_id, occupant["id"])
                )

        after = client.get("/shelters/availability").get_json()
        camp = self._payload_shelter(after, self.camp_a_id)
        self.assertEqual(camp["status"], "available")
        self.assertEqual(camp["occupancy"], 0)
        self.assertEqual(camp["available_beds"], 3)
        self.assertEqual(camp["alternatives"], [])

    def test_shelter_page_renders_metrics_cards_and_live_feed(self):
        self._register(self.camp_a_id, "Page Family", 3)
        client = self.app.test_client()
        self._login_user(client)
        page = client.get("/shelters")

        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Check shelter space before travelling", page.data)
        self.assertIn(b'data-availability-url="/shelters/availability"', page.data)
        self.assertIn(b"/static/js/shelter_availability.js", page.data)
        self.assertIn(b"/static/css/shelters.css", page.data)
        self.assertIn(b'id="shelter-refresh"', page.data)
        self.assertIn(b'id="shelter-summary-count"', page.data)
        self.assertIn(b'id="shelter-summary-capacity"', page.data)
        self.assertIn(b'id="shelter-summary-occupancy"', page.data)
        self.assertIn(b'id="shelter-summary-available"', page.data)
        self.assertIn(
            f'data-shelter-id="{self.camp_a_id}"'.encode(), page.data
        )
        self.assertIn(f"API Full Camp {self.suffix}".encode(), page.data)
        self.assertIn(f"API Nearby Camp {self.suffix}".encode(), page.data)
        self.assertNotIn(f"API Inactive Camp {self.suffix}".encode(), page.data)
        self.assertIn(b"Nearby alternatives", page.data)
        self.assertIn(b"Full", page.data)
        self.assertIn(b"/shelters/manage", page.data)
        self.assertIn(b"Shelter manager", page.data)

        admin_client = self.app.test_client()
        self._login_admin(admin_client)
        admin_page = admin_client.get("/shelters")
        self.assertEqual(admin_page.status_code, 200)
        self.assertNotIn(b'href="/shelters/manage"', admin_page.data)
        self.assertIn(b"/admin/shelters", admin_page.data)

    def test_shelter_page_shows_load_error_state(self):
        client = self.app.test_client()
        self._login_user(client)
        with patch.object(
            ShelterModel, "list_public", side_effect=RuntimeError("db down")
        ):
            page = client.get("/shelters")

        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Shelter availability could not be loaded.", page.data)
        self.assertIn(
            b"Refresh the page or check the MySQL connection.", page.data
        )
        self.assertIn(
            b"Unable to load shelter availability from MySQL.", page.data
        )
        self.assertNotIn(b"data-shelter-id=", page.data)

    def test_availability_api_handles_query_and_session_errors(self):
        client = self.app.test_client()
        self._login_user(client)
        with patch.object(
            ShelterModel, "list_public", side_effect=RuntimeError("db down")
        ):
            response = client.get("/shelters/availability")
        self.assertEqual(response.status_code, 500)
        self.assertTrue(response.is_json)
        self.assertEqual(
            response.get_json(),
            {"error": "Unable to load shelter availability."},
        )

        anonymous = self.app.test_client()
        with patch(
            "app.controllers.sheltercontroller._load_verified_session_user",
            side_effect=RuntimeError("session store down"),
        ):
            response = anonymous.get("/shelters/availability")
        self.assertEqual(response.status_code, 503)
        self.assertTrue(response.is_json)
        self.assertEqual(
            response.get_json(),
            {"error": "Unable to verify your session."},
        )


if __name__ == "__main__":
    unittest.main()
