import unittest
import uuid

from app import create_app
from app.models.sheltermodel import ShelterModel
from app.models.user import User
from app.utils.db import get_db_connection


class ShelterModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testing=True)
        with cls.app.app_context():
            User.ensure_schema()
            ShelterModel.ensure_schema()

    def setUp(self):
        self.suffix = uuid.uuid4().hex[:8]
        digits = str(int(self.suffix, 16))[:10].ljust(10, "5")
        self.emails = []

        with self.app.app_context():
            self.manager_id = self._create_user(
                f"Model Manager {self.suffix}",
                f"shelter_model_manager_{self.suffix}@example.com",
                f"95{digits[:8]}",
                "user",
                1,
            )
            self.other_manager_id = self._create_user(
                f"Model Other Manager {self.suffix}",
                f"shelter_model_other_{self.suffix}@example.com",
                f"96{digits[:8]}",
                "user",
                1,
            )
            self.unverified_id = self._create_user(
                f"Model Unverified {self.suffix}",
                f"shelter_model_unverified_{self.suffix}@example.com",
                f"94{digits[:8]}",
                "user",
                0,
            )
            self.admin_id = self._create_user(
                f"Model Admin {self.suffix}",
                f"shelter_model_admin_{self.suffix}@example.com",
                f"93{digits[:8]}",
                "admin",
                1,
            )

            self.camp_ids = []
            self.main_id = self._create_camp(
                f"Model Main Camp {self.suffix}",
                "Kathmandu",
                10,
                27.7000,
                85.3100,
                1,
            )
            self.near_id = self._create_camp(
                f"Model Near Camp {self.suffix}",
                "Lalitpur",
                8,
                27.7100,
                85.3200,
                1,
            )
            self.far_id = self._create_camp(
                f"Model Far Camp {self.suffix}",
                "Bhaktapur",
                5,
                27.7200,
                85.3300,
                1,
            )
            self.inactive_id = self._create_camp(
                f"Model Inactive Camp {self.suffix}",
                "Hetauda",
                7,
                27.4300,
                85.0300,
                0,
            )
            self.no_coord_id = self._create_camp(
                f"Model No Coord Camp {self.suffix}",
                "Pokhara",
                4,
                None,
                None,
                1,
            )

    def tearDown(self):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    placeholders = ", ".join(["%s"] * len(self.camp_ids))
                    cursor.execute(
                        f"DELETE FROM relief_camps WHERE id IN ({placeholders})",
                        tuple(self.camp_ids),
                    )
                    email_placeholders = ", ".join(["%s"] * len(self.emails))
                    cursor.execute(
                        f"DELETE FROM users WHERE LOWER(TRIM(email)) "
                        f"IN ({email_placeholders})",
                        tuple(self.emails),
                    )
                conn.commit()
            finally:
                conn.close()

    def _create_user(self, full_name, email, phone, role, is_verified):
        self.emails.append(email.lower())
        return User.create(
            full_name=full_name,
            email=email,
            phone=phone,
            password="ShelterPass@123",
            role=role,
            is_verified=is_verified,
        )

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
            self.camp_ids.append(camp_id)
            return camp_id
        finally:
            conn.close()

    def _insert_occupant(self, shelter_id, name, count, status="inside"):
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO shelter_occupants
                        (shelter_id, full_name, people_count, status,
                         registered_by, left_at)
                    VALUES (%s, %s, %s, %s, %s,
                            CASE WHEN %s = 'left' THEN NOW() ELSE NULL END)
                    """,
                    (shelter_id, name, count, status, self.manager_id, status),
                )
                occupant_id = cursor.lastrowid
            conn.commit()
            return occupant_id
        finally:
            conn.close()

    def _count_inside(self, shelter_id):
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

    def _shelter_row(self, shelter_id):
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, full_name, phone, people_count, status,
                           left_at, registered_by
                    FROM shelter_occupants
                    WHERE shelter_id = %s
                    ORDER BY id DESC
                    LIMIT 1
                    """,
                    (shelter_id,),
                )
                return cursor.fetchone()
        finally:
            conn.close()

    def test_format_shelter_handles_zero_and_over_capacity(self):
        zero_capacity = ShelterModel._format_shelter(
            {
                "id": 1,
                "camp_name": "Zero Camp",
                "location": None,
                "capacity": 0,
                "occupancy": 0,
                "is_active": 1,
                "latitude": None,
                "longitude": None,
                "manager_user_id": None,
                "manager_name": None,
                "manager_email": None,
            }
        )
        self.assertEqual(zero_capacity["capacity"], 0)
        self.assertEqual(zero_capacity["available_beds"], 0)
        self.assertEqual(zero_capacity["occupancy_percent"], 100)
        self.assertEqual(zero_capacity["status"], "full")
        self.assertEqual(zero_capacity["location"], "")
        self.assertEqual(zero_capacity["address"], "")
        self.assertIsNone(zero_capacity["latitude"])
        self.assertIsNone(zero_capacity["longitude"])
        self.assertEqual(zero_capacity["manager_name"], "")
        self.assertEqual(zero_capacity["manager_email"], "")

        over_capacity = ShelterModel._format_shelter(
            {
                "id": 2,
                "camp_name": "Busy Camp",
                "location": "Kathmandu",
                "capacity": 5,
                "occupancy": 9,
                "is_active": 1,
                "latitude": "27.7000000",
                "longitude": "85.3100000",
                "manager_user_id": 7,
                "manager_name": "Camp Manager",
                "manager_email": "camp@example.com",
            }
        )
        self.assertEqual(over_capacity["available_beds"], 0)
        self.assertEqual(over_capacity["occupancy_percent"], 100)
        self.assertEqual(over_capacity["status"], "full")
        self.assertEqual(over_capacity["latitude"], 27.7)
        self.assertEqual(over_capacity["longitude"], 85.31)
        self.assertEqual(over_capacity["manager_name"], "Camp Manager")

        partially_full = ShelterModel._format_shelter(
            {
                "id": 3,
                "camp_name": "Open Camp",
                "location": "Lalitpur",
                "capacity": 9,
                "occupancy": 3,
                "is_active": 0,
                "latitude": 27.6678,
                "longitude": 85.3192,
                "manager_user_id": None,
                "manager_name": None,
                "manager_email": None,
            }
        )
        self.assertEqual(partially_full["available_beds"], 6)
        self.assertEqual(partially_full["occupancy_percent"], 33)
        self.assertEqual(partially_full["status"], "available")
        self.assertFalse(partially_full["is_active"])

    def test_distance_km_is_zero_for_same_point_and_symmetric(self):
        self.assertEqual(ShelterModel._distance_km(27.7, 85.3, 27.7, 85.3), 0)
        forward = ShelterModel._distance_km(27.7172, 85.3240, 27.6678, 85.3192)
        backward = ShelterModel._distance_km(27.6678, 85.3192, 27.7172, 85.3240)
        self.assertAlmostEqual(forward, 5.5, delta=0.2)
        self.assertAlmostEqual(forward, backward, places=6)

    def test_alternatives_skip_self_full_and_unknown_coordinates(self):
        full_shelter = {
            "id": 1,
            "camp_name": "Full Camp",
            "location": "Kathmandu",
            "available_beds": 0,
            "latitude": 27.7000,
            "longitude": 85.3100,
        }
        shelters = [
            full_shelter,
            {
                "id": 2,
                "camp_name": "Closest Camp",
                "location": "Kathmandu",
                "available_beds": 4,
                "latitude": 27.7010,
                "longitude": 85.3110,
            },
            {
                "id": 3,
                "camp_name": "Middle Camp",
                "location": "Lalitpur",
                "available_beds": 6,
                "latitude": 27.7200,
                "longitude": 85.3300,
            },
            {
                "id": 4,
                "camp_name": "Full Other Camp",
                "location": "Lalitpur",
                "available_beds": 0,
                "latitude": 27.7020,
                "longitude": 85.3120,
            },
            {
                "id": 5,
                "camp_name": "Unknown Location Camp",
                "location": "Pokhara",
                "available_beds": 2,
                "latitude": None,
                "longitude": None,
            },
            {
                "id": 6,
                "camp_name": "Farthest Camp",
                "location": "Bhaktapur",
                "available_beds": 9,
                "latitude": 27.7400,
                "longitude": 85.3600,
            },
        ]

        alternatives = ShelterModel._alternatives(full_shelter, shelters)

        self.assertEqual(len(alternatives), 3)
        self.assertEqual([item["id"] for item in alternatives], [2, 3, 6])
        self.assertEqual(alternatives[0]["distance_km"], 0.1)
        self.assertEqual(alternatives[0]["available_beds"], 4)
        self.assertEqual(alternatives[0]["address"], "Kathmandu")
        self.assertLess(alternatives[0]["distance_km"], alternatives[1]["distance_km"])

    def test_alternatives_place_missing_coordinates_last(self):
        full_shelter = {
            "id": 10,
            "camp_name": "Full Camp",
            "location": "Kathmandu",
            "available_beds": 0,
            "latitude": 27.7000,
            "longitude": 85.3100,
        }
        shelters = [
            full_shelter,
            {
                "id": 11,
                "camp_name": "No Coordinates",
                "location": "Pokhara",
                "available_beds": 3,
                "latitude": None,
                "longitude": None,
            },
            {
                "id": 12,
                "camp_name": "Far Camp",
                "location": "Bhaktapur",
                "available_beds": 5,
                "latitude": 27.8000,
                "longitude": 85.5000,
            },
        ]

        alternatives = ShelterModel._alternatives(full_shelter, shelters, limit=2)

        self.assertEqual([item["id"] for item in alternatives], [12, 11])
        self.assertIsNotNone(alternatives[0]["distance_km"])
        self.assertIsNone(alternatives[1]["distance_km"])

    def test_alternatives_empty_when_every_other_shelter_is_full(self):
        full_shelter = {
            "id": 20,
            "camp_name": "Full Camp",
            "location": "Kathmandu",
            "available_beds": 0,
            "latitude": 27.7000,
            "longitude": 85.3100,
        }
        other = {
            "id": 21,
            "camp_name": "Also Full",
            "location": "Lalitpur",
            "available_beds": 0,
            "latitude": 27.7005,
            "longitude": 85.3105,
        }
        self.assertEqual(
            ShelterModel._alternatives(full_shelter, [full_shelter, other]), []
        )

    def test_summarize_adds_capacity_occupancy_and_full_count(self):
        summary = ShelterModel.summarize(
            [
                {
                    "capacity": 10,
                    "occupancy": 10,
                    "available_beds": 0,
                    "status": "full",
                },
                {
                    "capacity": 8,
                    "occupancy": 3,
                    "available_beds": 5,
                    "status": "available",
                },
                {
                    "capacity": 4,
                    "occupancy": 4,
                    "available_beds": 0,
                    "status": "full",
                },
            ]
        )
        self.assertEqual(
            summary,
            {
                "shelter_count": 3,
                "total_capacity": 22,
                "total_occupancy": 17,
                "available_beds": 5,
                "full_shelters": 2,
            },
        )

    def test_ensure_schema_adds_columns_tables_and_indexes(self):
        with self.app.app_context():
            ShelterModel.ensure_schema()
            ShelterModel.ensure_schema()
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute("SHOW COLUMNS FROM relief_camps")
                    columns = {row["Field"] for row in cursor.fetchall()}
                    self.assertIn("latitude", columns)
                    self.assertIn("longitude", columns)
                    self.assertIn("manager_user_id", columns)

                    cursor.execute(
                        "SHOW INDEX FROM relief_camps "
                        "WHERE Key_name = 'uq_relief_camps_manager'"
                    )
                    self.assertIsNotNone(cursor.fetchone())

                    cursor.execute("SHOW TABLES LIKE 'shelter_occupants'")
                    self.assertIsNotNone(cursor.fetchone())

                    cursor.execute("SHOW COLUMNS FROM shelter_occupants")
                    occupant_columns = {row["Field"] for row in cursor.fetchall()}
                    self.assertTrue(
                        {
                            "shelter_id",
                            "full_name",
                            "phone",
                            "people_count",
                            "status",
                            "registered_by",
                            "registered_at",
                            "left_at",
                        }.issubset(occupant_columns)
                    )

                    cursor.execute(
                        """
                        SELECT COUNT(*) AS total
                        FROM relief_camps
                        WHERE camp_name = 'Kathmandu Relief Camp'
                        """
                    )
                    self.assertEqual(int(cursor.fetchone()["total"]), 1)
            finally:
                conn.close()

    def test_list_public_and_list_all_handle_inactive_shelters(self):
        with self.app.app_context():
            public_ids = {item["id"] for item in ShelterModel.list_public()}
            all_ids = {item["id"] for item in ShelterModel.list_all()}

            self.assertIn(self.main_id, public_ids)
            self.assertNotIn(self.inactive_id, public_ids)
            self.assertIn(self.inactive_id, all_ids)
            self.assertEqual(
                ShelterModel.get_by_id(self.inactive_id)["is_active"], False
            )
            self.assertIsNone(ShelterModel.get_by_id(999999999))

            no_coord = next(
                item
                for item in ShelterModel.list_public()
                if item["id"] == self.no_coord_id
            )
            self.assertIsNone(no_coord["latitude"])
            self.assertEqual(no_coord["alternatives"], [])

    def test_find_by_manager_returns_only_assigned_shelter(self):
        with self.app.app_context():
            self.assertIsNone(ShelterModel.find_by_manager(self.manager_id))
            self.assertIsNone(ShelterModel.find_by_manager(None))

            ok, message = ShelterModel.assign_manager(
                self.main_id, self.manager_id
            )
            self.assertTrue(ok, message)
            shelter = ShelterModel.find_by_manager(self.manager_id)
            self.assertIsNotNone(shelter)
            self.assertEqual(shelter["id"], self.main_id)
            self.assertEqual(shelter["manager_user_id"], self.manager_id)

    def test_list_occupants_ignores_deregistered_rows(self):
        with self.app.app_context():
            self._insert_occupant(self.main_id, "Inside Person", 2, "inside")
            self._insert_occupant(self.main_id, "Left Person", 3, "left")
            self._insert_occupant(self.near_id, "Other Camp Person", 1, "inside")

            occupants = ShelterModel.list_occupants(self.main_id)
            names = [item["full_name"] for item in occupants]
            self.assertEqual(names, ["Inside Person"])
            self.assertEqual(occupants[0]["people_count"], 2)

            main = ShelterModel.get_by_id(self.main_id)
            self.assertEqual(main["occupancy"], 2)
            self.assertEqual(main["available_beds"], 8)

    def test_register_occupant_trims_values_and_returns_message(self):
        with self.app.app_context():
            ok, message = ShelterModel.register_occupant(
                self.main_id,
                "  Hari Family  ",
                "  9812345678  ",
                " 3 ",
                self.manager_id,
            )
            self.assertTrue(ok, message)
            self.assertEqual(message, "Registered Hari Family (3 people).")

            row = self._shelter_row(self.main_id)
            self.assertEqual(row["full_name"], "Hari Family")
            self.assertEqual(row["phone"], "9812345678")
            self.assertEqual(row["people_count"], 3)
            self.assertEqual(row["status"], "inside")
            self.assertEqual(row["registered_by"], self.manager_id)
            self.assertIsNone(row["left_at"])

            ok, message = ShelterModel.register_occupant(
                self.main_id,
                "Single Person",
                "   ",
                "1",
                self.manager_id,
            )
            self.assertTrue(ok, message)
            self.assertEqual(message, "Registered Single Person (1 person).")
            row = self._shelter_row(self.main_id)
            self.assertIsNone(row["phone"])
            self.assertEqual(self._count_inside(self.main_id), 4)

    def test_register_occupant_rejects_invalid_input(self):
        cases = [
            ("", "9800000000", "1", "Enter the occupant's full name."),
            ("   ", "9800000000", "1", "Enter the occupant's full name."),
            ("A" * 121, "9800000000", "1", "Full name must be 120 characters or fewer."),
            ("Valid Name", "1" * 21, "1", "Phone number must be 20 characters or fewer."),
            ("Valid Name", "", "abc", "Number of people must be a whole number."),
            ("Valid Name", "", "", "Number of people must be a whole number."),
            ("Valid Name", "", "2.5", "Number of people must be a whole number."),
            ("Valid Name", "", "0", "Number of people must be at least 1."),
            ("Valid Name", "", "-3", "Number of people must be at least 1."),
            ("Valid Name", "", "101", "Number of people must be 100 or fewer."),
        ]
        with self.app.app_context():
            for name, phone, people, expected in cases:
                ok, message = ShelterModel.register_occupant(
                    self.main_id, name, phone, people, self.manager_id
                )
                self.assertFalse(ok, (name, phone, people))
                self.assertEqual(message, expected)
            self.assertEqual(self._count_inside(self.main_id), 0)

    def test_register_occupant_checks_status_and_capacity(self):
        with self.app.app_context():
            ok, message = ShelterModel.register_occupant(
                999999999, "Missing Shelter", "", "1", self.manager_id
            )
            self.assertFalse(ok)
            self.assertEqual(message, "Shelter not found or inactive.")

            ok, message = ShelterModel.register_occupant(
                self.inactive_id, "Inactive Shelter", "", "1", self.manager_id
            )
            self.assertFalse(ok)
            self.assertEqual(message, "Shelter not found or inactive.")

            ok, message = ShelterModel.register_occupant(
                self.main_id, "First Group", "", "9", self.manager_id
            )
            self.assertTrue(ok, message)

            ok, message = ShelterModel.register_occupant(
                self.main_id, "Too Many", "", "2", self.manager_id
            )
            self.assertFalse(ok)
            self.assertEqual(message, "Not enough beds available at this shelter.")
            self.assertEqual(self._count_inside(self.main_id), 9)

            ok, message = ShelterModel.register_occupant(
                self.main_id, "Last Bed", "", "1", self.manager_id
            )
            self.assertTrue(ok, message)
            self.assertEqual(self._count_inside(self.main_id), 10)

            shelter = ShelterModel.get_by_id(self.main_id)
            self.assertEqual(shelter["status"], "full")
            self.assertEqual(shelter["available_beds"], 0)

    def test_remove_occupant_marks_left_and_checks_shelter(self):
        with self.app.app_context():
            ok, message = ShelterModel.register_occupant(
                self.main_id, "Leaving Person", "", "2", self.manager_id
            )
            self.assertTrue(ok, message)
            occupant_id = self._shelter_row(self.main_id)["id"]

            self.assertFalse(ShelterModel.remove_occupant(self.near_id, occupant_id))
            self.assertEqual(self._count_inside(self.main_id), 2)

            self.assertTrue(ShelterModel.remove_occupant(self.main_id, occupant_id))
            self.assertEqual(self._count_inside(self.main_id), 0)
            row = self._shelter_row(self.main_id)
            self.assertEqual(row["status"], "left")
            self.assertIsNotNone(row["left_at"])
            self.assertFalse(ShelterModel.remove_occupant(self.main_id, occupant_id))

    def test_update_capacity_validates_range_and_occupancy(self):
        with self.app.app_context():
            cases = [
                ("abc", "Capacity must be a whole number."),
                ("", "Capacity must be a whole number."),
                ("5.5", "Capacity must be a whole number."),
                ("0", "Capacity must be between 1 and 100000."),
                ("-4", "Capacity must be between 1 and 100000."),
                ("100001", "Capacity must be between 1 and 100000."),
            ]
            for value, expected in cases:
                ok, message = ShelterModel.update_capacity(self.main_id, value)
                self.assertFalse(ok, value)
                self.assertEqual(message, expected)

            ok, message = ShelterModel.update_capacity(999999999, "10")
            self.assertFalse(ok)
            self.assertEqual(message, "Shelter not found.")

            ok, message = ShelterModel.update_capacity(self.main_id, " 12 ")
            self.assertTrue(ok, message)
            self.assertEqual(message, "Shelter capacity updated.")
            self.assertEqual(ShelterModel.get_by_id(self.main_id)["capacity"], 12)

            self._insert_occupant(self.main_id, "Group", 4, "inside")
            ok, message = ShelterModel.update_capacity(self.main_id, "3")
            self.assertFalse(ok)
            self.assertEqual(
                message,
                "Capacity cannot be lower than current occupancy (4).",
            )
            self.assertEqual(ShelterModel.get_by_id(self.main_id)["capacity"], 12)

            ok, message = ShelterModel.update_capacity(self.main_id, "4")
            self.assertTrue(ok, message)
            shelter = ShelterModel.get_by_id(self.main_id)
            self.assertEqual(shelter["capacity"], 4)
            self.assertEqual(shelter["status"], "full")

    def test_assign_manager_validates_user_role_verification_and_uniqueness(self):
        with self.app.app_context():
            ok, message = ShelterModel.assign_manager(999999999, self.manager_id)
            self.assertFalse(ok)
            self.assertEqual(message, "Shelter not found.")

            ok, message = ShelterModel.assign_manager(self.main_id, self.admin_id)
            self.assertFalse(ok)
            self.assertEqual(message, "Choose a regular user account.")

            ok, message = ShelterModel.assign_manager(
                self.main_id, self.unverified_id
            )
            self.assertFalse(ok)
            self.assertEqual(message, "That user account is not verified yet.")

            ok, message = ShelterModel.assign_manager(self.main_id, self.manager_id)
            self.assertTrue(ok, message)
            self.assertEqual(message, "Shelter manager assigned.")

            ok, message = ShelterModel.assign_manager(self.near_id, self.manager_id)
            self.assertFalse(ok)
            self.assertIn("That user already manages", message)
            self.assertIn(f"Model Main Camp {self.suffix}", message)
            self.assertIsNone(ShelterModel.get_by_id(self.near_id)["manager_user_id"])

            ok, message = ShelterModel.assign_manager(
                self.near_id, self.other_manager_id
            )
            self.assertTrue(ok, message)
            self.assertEqual(
                ShelterModel.get_by_id(self.near_id)["manager_user_id"],
                self.other_manager_id,
            )

            ok, message = ShelterModel.assign_manager(
                self.main_id, self.other_manager_id
            )
            self.assertFalse(ok)
            self.assertIn("That user already manages", message)

            ok, message = ShelterModel.assign_manager(self.main_id, self.manager_id)
            self.assertTrue(ok, message)
            self.assertEqual(
                ShelterModel.get_by_id(self.main_id)["manager_user_id"],
                self.manager_id,
            )

            ok, message = ShelterModel.assign_manager(self.main_id, None)
            self.assertTrue(ok, message)
            self.assertEqual(message, "Manager removed from this shelter.")
            self.assertIsNone(
                ShelterModel.get_by_id(self.main_id)["manager_user_id"]
            )

            ok, message = ShelterModel.assign_manager(self.main_id, None)
            self.assertTrue(ok, message)


if __name__ == "__main__":
    unittest.main()
