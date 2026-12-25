import unittest
import uuid

from app import create_app
from app.models.sheltermodel import ShelterModel
from app.models.user import User
from app.utils.db import get_db_connection


class ShelterAdminViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testing=True)
        with cls.app.app_context():
            User.ensure_schema()
            ShelterModel.ensure_schema()

    def setUp(self):
        self.suffix = uuid.uuid4().hex[:8]
        digits = str(int(self.suffix, 16))[:10].ljust(10, "3")
        self.admin_email = f"shelter_admin_view_{self.suffix}@example.com"
        self.admin_pw = "ShelterAdmin@123"
        self.manager1_email = f"shelter_admin_manager1_{self.suffix}@example.com"
        self.manager2_email = f"shelter_admin_manager2_{self.suffix}@example.com"
        self.user_email = f"shelter_admin_user_{self.suffix}@example.com"
        self.unverified_email = f"shelter_admin_unverified_{self.suffix}@example.com"
        self.app.config["ADMIN_EMAIL"] = self.admin_email
        self.app.config["ADMIN_PASSWORD"] = self.admin_pw

        with self.app.app_context():
            User.ensure_admin_account(
                email=self.admin_email,
                full_name=f"Shelter Admin View {self.suffix}",
                password=self.admin_pw,
            )
            self.manager1_id = User.create(
                full_name=f"Manager One {self.suffix}",
                email=self.manager1_email,
                phone=f"91{digits[:8]}",
                password="ManagerPass@123",
                role="user",
                is_verified=1,
            )
            self.manager2_id = User.create(
                full_name=f"Manager Two {self.suffix}",
                email=self.manager2_email,
                phone=f"92{digits[:8]}",
                password="ManagerPass@123",
                role="user",
                is_verified=1,
            )
            self.user_id = User.create(
                full_name=f"Regular User {self.suffix}",
                email=self.user_email,
                phone=f"93{digits[:8]}",
                password="UserPass@123",
                role="user",
                is_verified=1,
            )
            self.unverified_id = User.create(
                full_name=f"Unverified User {self.suffix}",
                email=self.unverified_email,
                phone=f"94{digits[:8]}",
                password="UserPass@123",
                role="user",
                is_verified=0,
            )
            self.camp_a_id = self._create_camp(
                f"Admin View Camp A {self.suffix}",
                "Kathmandu",
                5,
                27.7000,
                85.3100,
            )
            self.camp_b_id = self._create_camp(
                f"Admin View Camp B {self.suffix}",
                "Lalitpur",
                8,
                27.6800,
                85.3200,
            )
            ok, message = ShelterModel.assign_manager(
                self.camp_b_id, self.manager1_id
            )
            self.assertTrue(ok, message)

    def tearDown(self):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM relief_camps WHERE id IN (%s, %s)",
                        (self.camp_a_id, self.camp_b_id),
                    )
                    cursor.execute(
                        "DELETE FROM users WHERE LOWER(TRIM(email)) IN (%s, %s, %s, %s, %s)",
                        (
                            self.admin_email.lower(),
                            self.manager1_email.lower(),
                            self.manager2_email.lower(),
                            self.user_email.lower(),
                            self.unverified_email.lower(),
                        ),
                    )
                conn.commit()
            finally:
                conn.close()

    def _create_camp(self, name, location, capacity, latitude, longitude):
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
                    (name, location, capacity, latitude, longitude),
                )
                camp_id = cursor.lastrowid
            conn.commit()
            return camp_id
        finally:
            conn.close()

    def _login_admin(self, client):
        response = client.post(
            "/admin/login",
            data={"email": self.admin_email, "password": self.admin_pw},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin panel", response.data)

    def _login_user(self, client, email, password):
        response = client.post(
            "/login",
            data={"identity": email, "password": password},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)

    def _insert_occupant(self, camp_id, name, count, status="inside"):
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO shelter_occupants
                        (shelter_id, full_name, people_count, status)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (camp_id, name, count, status),
                )
                occupant_id = cursor.lastrowid
            conn.commit()
            return occupant_id
        finally:
            conn.close()

    def test_admin_shelter_page_access_control(self):
        anonymous = self.app.test_client()
        response = anonymous.get("/admin/shelters")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login", response.headers["Location"])

        response = anonymous.post(
            f"/admin/shelters/{self.camp_a_id}/capacity",
            data={"capacity": "99"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Please sign in through the Admin Login portal", response.data)

        user_client = self.app.test_client()
        self._login_user(user_client, self.user_email, "UserPass@123")
        response = user_client.get("/admin/shelters", follow_redirects=True)
        self.assertIn(b"not authorized to access the admin dashboard", response.data)
        self.assertNotIn(b"Shelter capacity control", response.data)

        response = user_client.post(
            f"/admin/shelters/{self.camp_a_id}/capacity",
            data={"capacity": "99"},
            follow_redirects=True,
        )
        self.assertIn(b"not authorized to access the admin dashboard", response.data)
        with self.app.app_context():
            self.assertEqual(
                ShelterModel.get_by_id(self.camp_a_id)["capacity"], 5
            )

        admin_client = self.app.test_client()
        self._login_admin(admin_client)
        page = admin_client.get("/admin/shelters")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Shelter capacity control", page.data)
        self.assertIn(b"Admin only", page.data)
        self.assertIn(f"Admin View Camp A {self.suffix}".encode(), page.data)
        self.assertIn(f"Admin View Camp B {self.suffix}".encode(), page.data)
        self.assertIn(
            f"Manager One {self.suffix}".encode(),
            page.data,
        )

    def test_admin_dashboard_links_to_shelter_controls(self):
        admin_client = self.app.test_client()
        self._login_admin(admin_client)

        page = admin_client.get("/admin/dashboard")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"/admin/shelters", page.data)
        self.assertIn(b"Shelter capacities", page.data)
        self.assertIn(
            b"View occupancy, update capacity, and assign shelter managers.",
            page.data,
        )
        self.assertIn(b"SHELTER", page.data)

    def test_admin_updates_capacity_and_rejects_invalid_values(self):
        admin_client = self.app.test_client()
        self._login_admin(admin_client)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/capacity",
            data={"capacity": " 12 "},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter capacity updated.", response.data)
        with self.app.app_context():
            self.assertEqual(
                ShelterModel.get_by_id(self.camp_a_id)["capacity"], 12
            )

        cases = [
            ("abc", "Capacity must be a whole number."),
            ("", "Capacity must be a whole number."),
            ("4.5", "Capacity must be a whole number."),
            ("0", "Capacity must be between 1 and 100000."),
            ("100001", "Capacity must be between 1 and 100000."),
        ]
        for value, expected in cases:
            response = admin_client.post(
                f"/admin/shelters/{self.camp_a_id}/capacity",
                data={"capacity": value},
                follow_redirects=True,
            )
            self.assertIn(expected.encode(), response.data)
            with self.app.app_context():
                self.assertEqual(
                    ShelterModel.get_by_id(self.camp_a_id)["capacity"], 12
                )

        response = admin_client.post(
            "/admin/shelters/999999999/capacity",
            data={"capacity": "10"},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter not found.", response.data)

    def test_admin_capacity_stays_above_occupancy(self):
        with self.app.app_context():
            self._insert_occupant(self.camp_a_id, "Family A", 2, "inside")
            self._insert_occupant(self.camp_a_id, "Family B", 2, "inside")
            self._insert_occupant(self.camp_a_id, "Left Family", 3, "left")

        admin_client = self.app.test_client()
        self._login_admin(admin_client)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/capacity",
            data={"capacity": "3"},
            follow_redirects=True,
        )
        self.assertIn(
            b"Capacity cannot be lower than current occupancy (4).",
            response.data,
        )
        with self.app.app_context():
            shelter = ShelterModel.get_by_id(self.camp_a_id)
            self.assertEqual(shelter["capacity"], 5)
            self.assertEqual(shelter["occupancy"], 4)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/capacity",
            data={"capacity": "4"},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter capacity updated.", response.data)
        with self.app.app_context():
            shelter = ShelterModel.get_by_id(self.camp_a_id)
            self.assertEqual(shelter["capacity"], 4)
            self.assertEqual(shelter["status"], "full")

        page = admin_client.get("/admin/shelters")
        self.assertIn(b"4 inside", page.data)
        self.assertIn(b"100% used", page.data)
        self.assertIn(b"Full", page.data)

    def test_admin_assigns_replaces_and_removes_manager(self):
        admin_client = self.app.test_client()
        self._login_admin(admin_client)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/manager",
            data={"manager_email": f"  {self.manager1_email.upper()}  "},
            follow_redirects=True,
        )
        self.assertIn(b"That user already manages", response.data)
        self.assertIn(f"Admin View Camp B {self.suffix}".encode(), response.data)
        with self.app.app_context():
            self.assertIsNone(
                ShelterModel.get_by_id(self.camp_a_id)["manager_user_id"]
            )

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/manager",
            data={"manager_email": f"  {self.manager2_email.upper()}  "},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter manager assigned.", response.data)
        self.assertIn(f"Manager Two {self.suffix}".encode(), response.data)
        with self.app.app_context():
            shelter = ShelterModel.get_by_id(self.camp_a_id)
            self.assertEqual(shelter["manager_user_id"], self.manager2_id)
            self.assertEqual(shelter["manager_email"], self.manager2_email)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_b_id}/manager",
            data={"manager_email": self.manager2_email},
            follow_redirects=True,
        )
        self.assertIn(b"That user already manages", response.data)
        self.assertIn(f"Admin View Camp A {self.suffix}".encode(), response.data)
        with self.app.app_context():
            self.assertEqual(
                ShelterModel.get_by_id(self.camp_b_id)["manager_user_id"],
                self.manager1_id,
            )

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/manager",
            data={"manager_email": ""},
            follow_redirects=True,
        )
        self.assertIn(b"Manager removed from this shelter.", response.data)
        with self.app.app_context():
            self.assertIsNone(
                ShelterModel.get_by_id(self.camp_a_id)["manager_user_id"]
            )

        page = admin_client.get("/admin/shelters")
        self.assertIn(b"Not assigned", page.data)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_b_id}/manager",
            data={"manager_email": "   "},
            follow_redirects=True,
        )
        self.assertIn(b"Manager removed from this shelter.", response.data)
        with self.app.app_context():
            self.assertIsNone(
                ShelterModel.get_by_id(self.camp_b_id)["manager_user_id"]
            )

    def test_admin_manager_assignment_rejects_invalid_accounts(self):
        admin_client = self.app.test_client()
        self._login_admin(admin_client)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/manager",
            data={"manager_email": f"missing_{self.suffix}@example.com"},
            follow_redirects=True,
        )
        self.assertIn(b"No user account found with that email.", response.data)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/manager",
            data={"manager_email": self.admin_email},
            follow_redirects=True,
        )
        self.assertIn(b"Choose a regular user account.", response.data)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/manager",
            data={"manager_email": self.unverified_email},
            follow_redirects=True,
        )
        self.assertIn(b"That user account is not verified yet.", response.data)

        response = admin_client.post(
            f"/admin/shelters/{self.camp_a_id}/manager",
            data={"manager_email": self.user_email},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter manager assigned.", response.data)
        with self.app.app_context():
            shelter = ShelterModel.get_by_id(self.camp_a_id)
            self.assertEqual(shelter["manager_user_id"], self.user_id)
            self.assertEqual(shelter["manager_email"], self.user_email)

        page = admin_client.get("/admin/shelters")
        self.assertIn(f"Regular User {self.suffix}".encode(), page.data)
        self.assertIn(self.user_email.encode(), page.data)

        response = admin_client.post(
            "/admin/shelters/999999999/manager",
            data={"manager_email": self.manager2_email},
            follow_redirects=True,
        )
        self.assertIn(b"Shelter not found.", response.data)

    def test_admin_page_shows_manager_occupancy_and_counts(self):
        with self.app.app_context():
            for index in range(5):
                self._insert_occupant(
                    self.camp_a_id, f"Camp A Guest {index}", 1, "inside"
                )
            self._insert_occupant(self.camp_b_id, "Camp B Guest", 3, "inside")
            self._insert_occupant(
                self.camp_b_id, "Camp B Left Guest", 2, "left"
            )
            all_shelters = ShelterModel.list_all()
            summary = ShelterModel.summarize(all_shelters)

        admin_client = self.app.test_client()
        self._login_admin(admin_client)
        page = admin_client.get("/admin/shelters")

        self.assertEqual(page.status_code, 200)
        self.assertIn(
            f"Shelters ({summary['shelter_count']})".encode(), page.data
        )
        self.assertIn(b"5 inside", page.data)
        self.assertIn(b"3 inside", page.data)
        self.assertIn(b"100% used", page.data)
        self.assertIn(b"38% used", page.data)
        self.assertIn(f"Manager One {self.suffix}".encode(), page.data)
        self.assertIn(self.manager1_email.encode(), page.data)
        self.assertIn(b"Not assigned", page.data)
        self.assertIn(
            f"/admin/shelters/{self.camp_a_id}/capacity".encode(), page.data
        )
        self.assertIn(
            f"/admin/shelters/{self.camp_b_id}/manager".encode(), page.data
        )


if __name__ == "__main__":
    unittest.main()
