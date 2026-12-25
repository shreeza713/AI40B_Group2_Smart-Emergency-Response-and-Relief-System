import unittest
import uuid

from app import create_app
from app.models.sheltermodel import ShelterModel
from app.models.user import User
from app.utils.db import get_db_connection


class ShelterFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testing=True)
        with cls.app.app_context():
            User.ensure_schema()
            ShelterModel.ensure_schema()

    def setUp(self):
        suffix = uuid.uuid4().hex[:8]
        self.suffix = suffix
        self.admin_email = f"shelter_admin_{suffix}@example.com"
        self.admin_pw = "ShelterAdmin@123"
        self.manager_email = f"shelter_manager_{suffix}@example.com"
        self.manager_pw = "ShelterManager@123"
        self.user_email = f"shelter_user_{suffix}@example.com"
        self.user_pw = "ShelterUser@123"
        digits = str(int(suffix, 16))[:10].ljust(10, "6")
        self.app.config["ADMIN_EMAIL"] = self.admin_email
        self.app.config["ADMIN_PASSWORD"] = self.admin_pw

        with self.app.app_context():
            admin = User.ensure_admin_account(
                email=self.admin_email,
                full_name=f"Shelter Admin {suffix}",
                password=self.admin_pw,
            )
            self.admin_id = admin["id"]
            self.manager_id = User.create(
                full_name=f"Shelter Manager {suffix}",
                email=self.manager_email,
                phone=f"96{digits[:8]}",
                password=self.manager_pw,
                role="user",
                is_verified=1,
            )
            self.user_id = User.create(
                full_name=f"Shelter User {suffix}",
                email=self.user_email,
                phone=f"97{digits[:8]}",
                password=self.user_pw,
                role="user",
                is_verified=1,
            )
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO relief_camps
                            (camp_name, location, capacity, is_active,
                             latitude, longitude)
                        VALUES (%s, %s, %s, 1, %s, %s)
                        """,
                        (
                            f"Test Full Shelter {suffix}",
                            "Kathmandu",
                            2,
                            27.7000,
                            85.3100,
                        ),
                    )
                    self.shelter_full_id = cursor.lastrowid
                    cursor.execute(
                        """
                        INSERT INTO relief_camps
                            (camp_name, location, capacity, is_active,
                             latitude, longitude)
                        VALUES (%s, %s, %s, 1, %s, %s)
                        """,
                        (
                            f"Test Nearby Shelter {suffix}",
                            "Lalitpur",
                            5,
                            27.7005,
                            85.3105,
                        ),
                    )
                    self.shelter_alt_id = cursor.lastrowid
                conn.commit()
            finally:
                conn.close()

        self.admin_client = self.app.test_client()
        self.user_client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM relief_camps WHERE id IN (%s, %s)",
                        (self.shelter_full_id, self.shelter_alt_id),
                    )
                    cursor.execute(
                        "DELETE FROM users WHERE LOWER(TRIM(email)) IN (%s, %s, %s)",
                        (
                            self.admin_email.lower(),
                            self.manager_email.lower(),
                            self.user_email.lower(),
                        ),
                    )
                conn.commit()
            finally:
                conn.close()

    def _login_admin(self, client):
        resp = client.post(
            "/admin/login",
            data={"email": self.admin_email, "password": self.admin_pw},
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Admin panel", resp.data)

    def _login_user(self, client, email, password):
        resp = client.post(
            "/login",
            data={"identity": email, "password": password},
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)

    def _occupant_count(self, shelter_id):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT COALESCE(SUM(people_count), 0) AS total
                        FROM shelter_occupants
                        WHERE shelter_id = %s AND status = 'inside'
                        """,
                        (shelter_id,),
                    )
                    return int(cursor.fetchone()["total"])
            finally:
                conn.close()

    def test_model_occupancy_and_alternatives(self):
        with self.app.app_context():
            ok, message = ShelterModel.register_occupant(
                self.shelter_full_id,
                "Tenant Family",
                "9800000000",
                2,
                self.manager_id,
            )
            self.assertTrue(ok, message)

            ok, message = ShelterModel.register_occupant(
                self.shelter_full_id,
                "Extra Person",
                "",
                1,
                self.manager_id,
            )
            self.assertFalse(ok)
            self.assertIn("Not enough beds", message)

            shelters = ShelterModel.list_public()
            full_shelter = next(
                item for item in shelters if item["id"] == self.shelter_full_id
            )
            self.assertEqual(full_shelter["status"], "full")
            self.assertEqual(full_shelter["occupancy"], 2)
            self.assertEqual(full_shelter["available_beds"], 0)
            self.assertTrue(full_shelter["alternatives"])
            self.assertEqual(
                full_shelter["alternatives"][0]["id"],
                self.shelter_alt_id,
            )
            self.assertIsNotNone(
                full_shelter["alternatives"][0]["distance_km"]
            )

            occupants = ShelterModel.list_occupants(self.shelter_full_id)
            self.assertEqual(len(occupants), 1)
            removed = ShelterModel.remove_occupant(
                self.shelter_full_id, occupants[0]["id"]
            )
            self.assertTrue(removed)
            self.assertEqual(self._occupant_count(self.shelter_full_id), 0)

            full_shelter = next(
                item
                for item in ShelterModel.list_public()
                if item["id"] == self.shelter_full_id
            )
            self.assertEqual(full_shelter["status"], "available")
            self.assertEqual(full_shelter["available_beds"], 2)

    def test_manager_and_admin_flow(self):
        self._login_admin(self.admin_client)
        page = self.admin_client.get("/admin/shelters")
        self.assertEqual(page.status_code, 200)
        self.assertIn(f"Test Full Shelter {self.suffix}".encode(), page.data)

        resp = self.admin_client.post(
            f"/admin/shelters/{self.shelter_full_id}/capacity",
            data={"capacity": "4"},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter capacity updated.", resp.data)
        with self.app.app_context():
            self.assertEqual(
                ShelterModel.get_by_id(self.shelter_full_id)["capacity"], 4
            )

        resp = self.admin_client.post(
            f"/admin/shelters/{self.shelter_full_id}/manager",
            data={"manager_email": self.manager_email},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter manager assigned.", resp.data)
        with self.app.app_context():
            shelter = ShelterModel.get_by_id(self.shelter_full_id)
            self.assertEqual(shelter["manager_user_id"], self.manager_id)
            self.assertEqual(shelter["manager_email"], self.manager_email)

        manager_client = self.app.test_client()
        self._login_user(manager_client, self.manager_email, self.manager_pw)
        manage_page = manager_client.get("/shelters/manage")
        self.assertEqual(manage_page.status_code, 200)
        self.assertIn(f"Test Full Shelter {self.suffix}".encode(), manage_page.data)

        resp = manager_client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "Displaced Family",
                "phone": "9812345678",
                "people_count": "4",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Registered Displaced Family (4 people).", resp.data)
        self.assertEqual(self._occupant_count(self.shelter_full_id), 4)

        resp = manager_client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "Late Arrival",
                "phone": "",
                "people_count": "1",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Not enough beds available at this shelter.", resp.data)
        self.assertEqual(self._occupant_count(self.shelter_full_id), 4)

        api_resp = manager_client.get("/shelters/availability")
        self.assertEqual(api_resp.status_code, 200)
        payload = api_resp.get_json()
        shelter_data = next(
            item
            for item in payload["shelters"]
            if item["id"] == self.shelter_full_id
        )
        self.assertEqual(shelter_data["status"], "full")
        self.assertEqual(shelter_data["occupancy"], 4)
        self.assertEqual(shelter_data["available_beds"], 0)
        self.assertIn(
            self.shelter_alt_id,
            [item["id"] for item in shelter_data["alternatives"]],
        )

        page = manager_client.get("/shelters")
        self.assertEqual(page.status_code, 200)
        self.assertIn(f"Test Full Shelter {self.suffix}".encode(), page.data)
        self.assertIn(b"Nearby alternatives", page.data)
        self.assertIn(f"Test Nearby Shelter {self.suffix}".encode(), page.data)

        resp = self.admin_client.post(
            f"/admin/shelters/{self.shelter_full_id}/capacity",
            data={"capacity": "2"},
            follow_redirects=True,
        )
        self.assertIn(b"Capacity cannot be lower than current occupancy", resp.data)

        with self.app.app_context():
            occupants = ShelterModel.list_occupants(self.shelter_full_id)
        resp = manager_client.post(
            f"/shelters/manage/occupants/{occupants[0]['id']}/leave",
            follow_redirects=True,
        )
        self.assertIn(b"Occupant deregistered.", resp.data)
        self.assertEqual(self._occupant_count(self.shelter_full_id), 0)

        resp = self.admin_client.post(
            f"/admin/shelters/{self.shelter_full_id}/manager",
            data={"manager_email": ""},
            follow_redirects=True,
        )
        self.assertIn(b"Manager removed from this shelter.", resp.data)
        with self.app.app_context():
            self.assertIsNone(
                ShelterModel.get_by_id(self.shelter_full_id)["manager_user_id"]
            )

    def test_access_control_and_unassigned_manager(self):
        anonymous = self.app.test_client()
        resp = anonymous.get("/shelters")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])
        api_resp = anonymous.get("/shelters/availability")
        self.assertEqual(api_resp.status_code, 401)

        self._login_user(self.user_client, self.user_email, self.user_pw)
        resp = self.user_client.get("/admin/shelters", follow_redirects=True)
        self.assertIn(b"not authorized to access the admin dashboard", resp.data)

        page = self.user_client.get("/shelters/manage")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"No shelter assigned", page.data)

        resp = self.user_client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "Unauthorized Person",
                "phone": "",
                "people_count": "1",
            },
            follow_redirects=True,
        )
        self.assertIn(b"No shelter is assigned to your account.", resp.data)
        self.assertEqual(self._occupant_count(self.shelter_full_id), 0)
        self.assertEqual(self._occupant_count(self.shelter_alt_id), 0)

        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO shelter_occupants
                            (shelter_id, full_name, people_count, status)
                        VALUES (%s, %s, 1, 'inside')
                        """,
                        (self.shelter_alt_id, "Other Shelter Person"),
                    )
                    other_occupant_id = cursor.lastrowid
                conn.commit()
            finally:
                conn.close()

        self._login_admin(self.admin_client)
        resp = self.admin_client.post(
            f"/admin/shelters/{self.shelter_full_id}/manager",
            data={"manager_email": self.manager_email},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter manager assigned.", resp.data)

        manager_client = self.app.test_client()
        self._login_user(manager_client, self.manager_email, self.manager_pw)
        resp = manager_client.post(
            f"/shelters/manage/occupants/{other_occupant_id}/leave",
            follow_redirects=True,
        )
        self.assertIn(b"Occupant not found.", resp.data)
        self.assertEqual(self._occupant_count(self.shelter_alt_id), 1)


if __name__ == "__main__":
    unittest.main()
