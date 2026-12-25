import unittest
import uuid

from app import create_app
from app.models.sheltermodel import ShelterModel
from app.models.user import User
from app.utils.db import get_db_connection


class ShelterManagerViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testing=True)
        with cls.app.app_context():
            User.ensure_schema()
            ShelterModel.ensure_schema()

    def setUp(self):
        self.suffix = uuid.uuid4().hex[:8]
        digits = str(int(self.suffix, 16))[:10].ljust(10, "4")
        self.admin_email = f"shelter_manager_admin_{self.suffix}@example.com"
        self.admin_pw = "ShelterAdmin@123"
        self.manager_email = f"shelter_manager_staff_{self.suffix}@example.com"
        self.manager_pw = "ShelterManager@123"
        self.user_email = f"shelter_manager_guest_{self.suffix}@example.com"
        self.user_pw = "ShelterGuest@123"
        self.app.config["ADMIN_EMAIL"] = self.admin_email
        self.app.config["ADMIN_PASSWORD"] = self.admin_pw

        with self.app.app_context():
            User.ensure_admin_account(
                email=self.admin_email,
                full_name=f"Shelter Desk Admin {self.suffix}",
                password=self.admin_pw,
            )
            self.manager_id = User.create(
                full_name=f"Shelter Desk Manager {self.suffix}",
                email=self.manager_email,
                phone=f"98{digits[:8]}",
                password=self.manager_pw,
                role="user",
                is_verified=1,
            )
            self.user_id = User.create(
                full_name=f"Shelter Desk User {self.suffix}",
                email=self.user_email,
                phone=f"97{digits[:8]}",
                password=self.user_pw,
                role="user",
                is_verified=1,
            )
            self.camp_id = self._create_camp(
                f"Manager Desk Camp {self.suffix}",
                "Kathmandu",
                4,
                27.7000,
                85.3100,
            )
            self.other_camp_id = self._create_camp(
                f"Manager Desk Other {self.suffix}",
                "Lalitpur",
                3,
                27.6800,
                85.3200,
            )

    def tearDown(self):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM relief_camps WHERE id IN (%s, %s)",
                        (self.camp_id, self.other_camp_id),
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

    def _login_user(self, client, email, password):
        response = client.post(
            "/login",
            data={"identity": email, "password": password},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Invalid", response.data)

    def _login_admin(self, client):
        response = client.post(
            "/admin/login",
            data={"email": self.admin_email, "password": self.admin_pw},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin panel", response.data)

    def _assign_manager(self, camp_id, user_id):
        with self.app.app_context():
            ok, message = ShelterModel.assign_manager(camp_id, user_id)
        self.assertTrue(ok, message)

    def _count_inside(self, camp_id):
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
                        (camp_id,),
                    )
                    return int(cursor.fetchone()["total"])
            finally:
                conn.close()

    def _occupant_rows(self, camp_id):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT id, full_name, phone, people_count,
                               status, registered_by, left_at
                        FROM shelter_occupants
                        WHERE shelter_id = %s
                        ORDER BY id
                        """,
                        (camp_id,),
                    )
                    return cursor.fetchall()
            finally:
                conn.close()

    def _insert_occupant_direct(self, camp_id, name, count, phone=None):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO shelter_occupants
                            (shelter_id, full_name, phone, people_count,
                             status, registered_by)
                        VALUES (%s, %s, %s, %s, 'inside', %s)
                        """,
                        (camp_id, name, phone, count, self.manager_id),
                    )
                    occupant_id = cursor.lastrowid
                conn.commit()
                return occupant_id
            finally:
                conn.close()

    def test_manager_pages_require_login_and_regular_user(self):
        anonymous = self.app.test_client()
        response = anonymous.get("/shelters/manage")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

        response = anonymous.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "No Login Person",
                "phone": "",
                "people_count": "1",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

        admin_client = self.app.test_client()
        self._login_admin(admin_client)
        response = admin_client.get("/shelters/manage", follow_redirects=True)
        self.assertIn(b"Administrators must use the Admin Dashboard.", response.data)
        self.assertNotIn(b"Shelter occupancy desk", response.data)

        response = admin_client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "Admin Trying To Register",
                "phone": "",
                "people_count": "1",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Administrators must use the Admin Dashboard.", response.data)
        self.assertEqual(self._count_inside(self.camp_id), 0)

    def test_unassigned_user_cannot_manage_any_shelter(self):
        self._insert_occupant_direct(self.other_camp_id, "Other Camp Guest", 1)
        client = self.app.test_client()
        self._login_user(client, self.user_email, self.user_pw)

        page = client.get("/shelters/manage")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"No shelter assigned", page.data)
        self.assertIn(b"Your account is not linked to a shelter", page.data)

        response = client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "Unassigned Guest",
                "phone": "9800000000",
                "people_count": "1",
            },
            follow_redirects=True,
        )
        self.assertIn(b"No shelter is assigned to your account.", response.data)
        self.assertEqual(self._count_inside(self.camp_id), 0)

        response = client.post(
            "/shelters/manage/occupants/999999999/leave",
            follow_redirects=True,
        )
        self.assertIn(b"No shelter is assigned to your account.", response.data)
        self.assertEqual(self._count_inside(self.other_camp_id), 1)

    def test_manager_registers_lists_and_deregisters_occupant(self):
        self._assign_manager(self.camp_id, self.manager_id)
        client = self.app.test_client()
        self._login_user(client, self.manager_email, self.manager_pw)

        page = client.get("/shelters/manage")
        self.assertEqual(page.status_code, 200)
        self.assertIn(f"Manager Desk Camp {self.suffix}".encode(), page.data)
        self.assertIn(b"No occupants registered", page.data)
        self.assertIn(b"New arrivals will appear here", page.data)

        response = client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "  Sita Family  ",
                "phone": " 9801112223 ",
                "people_count": "3",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Registered Sita Family (3 people).", response.data)
        self.assertIn(b"Sita Family", response.data)
        self.assertIn(b"9801112223", response.data)
        self.assertIn(b"Currently inside (1 entries)", response.data)
        self.assertIn(b"3 people", response.data)

        rows = self._occupant_rows(self.camp_id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["full_name"], "Sita Family")
        self.assertEqual(rows[0]["phone"], "9801112223")
        self.assertEqual(rows[0]["people_count"], 3)
        self.assertEqual(rows[0]["status"], "inside")
        self.assertEqual(rows[0]["registered_by"], self.manager_id)
        self.assertIsNone(rows[0]["left_at"])
        sita_id = rows[0]["id"]

        response = client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "Ram Alone",
                "phone": "",
                "people_count": "1",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Registered Ram Alone (1 person).", response.data)
        self.assertIn(b"Not provided", response.data)
        self.assertIn(b"Currently inside (2 entries)", response.data)
        self.assertIn(b"This shelter is full.", response.data)

        response = client.post(
            f"/shelters/manage/occupants/{sita_id}/leave",
            follow_redirects=True,
        )
        self.assertIn(b"Occupant deregistered.", response.data)
        self.assertNotIn(b"Sita Family", response.data)
        self.assertIn(b"Currently inside (1 entries)", response.data)
        self.assertNotIn(b"This shelter is full.", response.data)
        self.assertEqual(self._count_inside(self.camp_id), 1)

        response = client.post(
            f"/shelters/manage/occupants/{sita_id}/leave",
            follow_redirects=True,
        )
        self.assertIn(b"Occupant not found.", response.data)
        self.assertEqual(self._count_inside(self.camp_id), 1)

        rows = self._occupant_rows(self.camp_id)
        by_name = {row["full_name"]: row for row in rows}
        self.assertEqual(by_name["Sita Family"]["status"], "left")
        self.assertIsNotNone(by_name["Sita Family"]["left_at"])
        self.assertEqual(by_name["Ram Alone"]["status"], "inside")

    def test_manager_registration_shows_validation_messages(self):
        self._assign_manager(self.camp_id, self.manager_id)
        client = self.app.test_client()
        self._login_user(client, self.manager_email, self.manager_pw)
        cases = [
            ("", "9800000000", "1", "Enter the occupant&#39;s full name."),
            ("A" * 121, "9800000000", "1", "Full name must be 120 characters or fewer."),
            ("Valid Guest", "1" * 21, "1", "Phone number must be 20 characters or fewer."),
            ("Valid Guest", "", "many", "Number of people must be a whole number."),
            ("Valid Guest", "", "0", "Number of people must be at least 1."),
            ("Valid Guest", "", "101", "Number of people must be 100 or fewer."),
        ]
        for name, phone, people, expected in cases:
            response = client.post(
                "/shelters/manage/occupants",
                data={
                    "full_name": name,
                    "phone": phone,
                    "people_count": people,
                },
                follow_redirects=True,
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn(expected.encode(), response.data)
        self.assertEqual(self._count_inside(self.camp_id), 0)

    def test_manager_cannot_exceed_capacity_and_full_warning_shows(self):
        self._assign_manager(self.camp_id, self.manager_id)
        client = self.app.test_client()
        self._login_user(client, self.manager_email, self.manager_pw)

        response = client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "Full House",
                "phone": "9811111111",
                "people_count": "4",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Registered Full House (4 people).", response.data)
        self.assertIn(
            b"This shelter is full. Deregister someone before registering new occupants.",
            response.data,
        )
        self.assertIn(b"4 people", response.data)

        response = client.post(
            "/shelters/manage/occupants",
            data={
                "full_name": "Extra Guest",
                "phone": "",
                "people_count": "1",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Not enough beds available at this shelter.", response.data)
        self.assertEqual(self._count_inside(self.camp_id), 4)
        self.assertIn(b"Currently inside (1 entries)", response.data)

        page = client.get("/shelters")
        self.assertEqual(page.status_code, 200)
        self.assertIn(f"Manager Desk Camp {self.suffix}".encode(), page.data)
        self.assertIn(b"Nearby alternatives", page.data)
        self.assertIn(f"Manager Desk Other {self.suffix}".encode(), page.data)

    def test_manager_cannot_remove_occupant_from_another_shelter(self):
        self._assign_manager(self.camp_id, self.manager_id)
        other_id = self._insert_occupant_direct(
            self.other_camp_id, "Other Shelter Guest", 2
        )
        client = self.app.test_client()
        self._login_user(client, self.manager_email, self.manager_pw)

        response = client.post(
            f"/shelters/manage/occupants/{other_id}/leave",
            follow_redirects=True,
        )
        self.assertIn(b"Occupant not found.", response.data)
        self.assertEqual(self._count_inside(self.other_camp_id), 2)
        self.assertEqual(self._count_inside(self.camp_id), 0)

        response = client.post(
            "/shelters/manage/occupants/999999999/leave",
            follow_redirects=True,
        )
        self.assertIn(b"Occupant not found.", response.data)

        rows = self._occupant_rows(self.other_camp_id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "inside")
        self.assertIsNone(rows[0]["left_at"])

    def test_manager_page_displays_occupant_without_phone(self):
        self._assign_manager(self.camp_id, self.manager_id)
        self._insert_occupant_direct(
            self.camp_id, "Existing Guest", 2, phone=None
        )
        client = self.app.test_client()
        self._login_user(client, self.manager_email, self.manager_pw)

        page = client.get("/shelters/manage")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Existing Guest", page.data)
        self.assertIn(b"Not provided", page.data)
        self.assertIn(b"Currently inside (1 entries)", page.data)
        self.assertIn(b"2 people", page.data)
        self.assertNotIn(b"No occupants registered", page.data)


if __name__ == "__main__":
    unittest.main()
