import unittest
import uuid

from app import create_app
from app.models.announcementmodel import AnnouncementModel
from app.models.analysismodel import ReportAnalyzer
from app.models.emergency_report import EmergencyReport
from app.models.reportflag import ReportFlag
from app.models.user import User
from app.utils.db import get_db_connection


class ReportAnalyzerTests(unittest.TestCase):
    def test_urgent_words_escalate_other_report(self):
        result = ReportAnalyzer.analyze(
            "Other",
            "Urgent! Please help now, we need rescue right now.",
        )
        self.assertTrue(result["is_urgent"])
        self.assertTrue(result["escalated"])
        self.assertEqual(result["auto_severity"], "Medium")
        self.assertFalse(result["is_flagged"])
        self.assertEqual(result["urgency_label"], "High")

    def test_critical_keywords_do_not_escalate_twice(self):
        result = ReportAnalyzer.analyze(
            "Medical Emergency",
            "Unconscious person is not breathing, help now.",
        )
        self.assertTrue(result["is_urgent"])
        self.assertFalse(result["escalated"])
        self.assertEqual(result["auto_severity"], "Critical")
        self.assertFalse(result["is_flagged"])

    def test_negated_keywords_do_not_trigger_urgency(self):
        result = ReportAnalyzer.analyze(
            "Other",
            "No fire and no injury, just a minor water leak in the lane.",
        )
        self.assertFalse(result["is_urgent"])
        self.assertEqual(result["urgency_score"], 0)
        self.assertFalse(result["escalated"])
        self.assertFalse(result["is_false"])
        self.assertFalse(result["is_spam"])

    def test_false_report_wording_is_flagged(self):
        result = ReportAnalyzer.analyze(
            "Other",
            "This is a fake report for testing.",
        )
        self.assertTrue(result["is_false"])
        self.assertTrue(result["is_flagged"])
        self.assertFalse(result["escalated"])
        self.assertEqual(result["flags"][0]["flag_type"], "false")
        self.assertIn("fake", result["flags"][0]["reason"])

    def test_spam_link_and_sales_words_are_flagged(self):
        result = ReportAnalyzer.analyze(
            "Other",
            "Click http://spam.example.com and buy free prize now.",
        )
        self.assertTrue(result["is_spam"])
        self.assertTrue(result["is_flagged"])
        self.assertFalse(result["is_false"])
        reasons = " ".join(flag["reason"] for flag in result["flags"])
        self.assertIn("Contains a web link", reasons)
        self.assertIn("Spam wording", reasons)

    def test_flagged_urgent_report_is_not_escalated(self):
        result = ReportAnalyzer.analyze(
            "Other",
            "Urgent! This is a fake report, please help now.",
        )
        self.assertTrue(result["is_urgent"])
        self.assertTrue(result["is_false"])
        self.assertTrue(result["is_flagged"])
        self.assertFalse(result["escalated"])
        self.assertEqual(result["auto_severity"], "Low")

    def test_all_caps_and_heavy_punctuation_increase_urgency(self):
        normal = ReportAnalyzer.analyze(
            "Other",
            "Water pipe is leaking near the school gate.",
        )
        urgent = ReportAnalyzer.analyze(
            "Other",
            "URGENT!!! WATER PIPE IS LEAKING NEAR THE SCHOOL GATE!!!",
        )
        self.assertGreater(urgent["urgency_score"], normal["urgency_score"])
        self.assertTrue(urgent["is_urgent"])
        self.assertFalse(urgent["is_flagged"])


class ReportAnalysisIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testing=True)
        with cls.app.app_context():
            User.ensure_schema()
            EmergencyReport.ensure_schema()
            AnnouncementModel.ensure_schema()

    def setUp(self):
        suffix = uuid.uuid4().hex[:8]
        self.suffix = suffix
        self.admin_email = f"analysis_admin_{suffix}@example.com"
        self.admin_pw = "AnalysisAdmin@123"
        self.user_email = f"analysis_user_{suffix}@example.com"
        self.user_pw = "AnalysisUser@123"
        self.app.config["ADMIN_EMAIL"] = self.admin_email
        self.app.config["ADMIN_PASSWORD"] = self.admin_pw
        digits = str(int(suffix, 16))[:10].ljust(10, "5")
        with self.app.app_context():
            admin_row = User.ensure_admin_account(
                email=self.admin_email,
                full_name=f"Analysis Admin {suffix}",
                password=self.admin_pw,
            )
            self.admin_name = admin_row["full_name"]
            self.user_id = User.create(
                full_name=f"Analysis User {suffix}",
                email=self.user_email,
                phone=f"96{digits[:8]}",
                password=self.user_pw,
                role="user",
                is_verified=1,
            )
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM emergency_reports WHERE user_id = %s",
                        (self.user_id,),
                    )
                    cursor.execute(
                        "DELETE FROM users WHERE LOWER(TRIM(email)) IN (%s, %s)",
                        (self.admin_email.lower(), self.user_email.lower()),
                    )
                conn.commit()
            finally:
                conn.close()

    def _login_admin(self):
        resp = self.client.post(
            "/admin/login",
            data={"email": self.admin_email, "password": self.admin_pw},
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Admin panel", resp.data)

    def _login_user(self):
        resp = self.client.post(
            "/login",
            data={"identity": self.user_email, "password": self.user_pw},
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)

    def _create_report(self, emergency_type, severity, description, location=None):
        with self.app.app_context():
            return EmergencyReport.create(
                user_id=self.user_id,
                emergency_type=emergency_type,
                severity=severity,
                description=description,
                location=location or f"Test Zone {self.suffix}",
                latitude=27.700000,
                longitude=85.300000,
            )

    def test_create_urgent_report_stores_escalated_analysis(self):
        with self.app.app_context():
            report = EmergencyReport.create(
                user_id=self.user_id,
                emergency_type="Other",
                severity="Low",
                description="Urgent! Please help now, we need rescue right now.",
                location=f"Urgent Zone {self.suffix}",
                latitude=27.700000,
                longitude=85.300000,
            )
            flags = ReportFlag.for_report(report["id"])
            admin_report = EmergencyReport.find_admin_by_id(report["id"])

        self.assertEqual(report["severity"], "Low")
        self.assertEqual(report["auto_severity"], "Medium")
        self.assertEqual(report["effective_severity"], "Medium")
        self.assertTrue(report["is_urgent"])
        self.assertTrue(report["escalated"])
        self.assertFalse(report["is_flagged"])
        self.assertEqual(flags, [])
        self.assertEqual(admin_report["auto_severity"], "Medium")

    def test_false_report_edit_re_evaluates_spam_then_genuine(self):
        report = self._create_report(
            "Other",
            "Low",
            "This is a fake report for checking.",
            location=f"Edit Zone {self.suffix}",
        )
        self.assertTrue(report["is_false"])
        self.assertTrue(report["is_flagged"])
        self.assertEqual(len(report["flags"]), 1)

        self._login_admin()

        resp_page = self.client.get(f"/admin/reports/{report['id']}/edit")
        self.assertEqual(resp_page.status_code, 200)
        self.assertIn(b"Save and re-evaluate", resp_page.data)
        self.assertIn(b"Suspected false report", resp_page.data)

        resp_bad = self.client.post(
            f"/admin/reports/{report['id']}/edit",
            data={
                "emergency_type": "Other",
                "description": "Too short",
                "next": "/admin/reports",
            },
        )
        self.assertEqual(resp_bad.status_code, 400)
        self.assertIn(b"at least 15 characters", resp_bad.data)

        resp_spam = self.client.post(
            f"/admin/reports/{report['id']}/edit",
            data={
                "emergency_type": "Other",
                "description": (
                    "URGENT!!! Buy now, free prize, click "
                    "http://spam.example.com"
                ),
                "next": "/admin/reports",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp_spam.status_code, 200)
        self.assertIn(b"Report re-evaluated after edit.", resp_spam.data)
        self.assertIn(b"Suspected spam", resp_spam.data)

        with self.app.app_context():
            spam_report = EmergencyReport.find_admin_by_id(report["id"])
            spam_flags = ReportFlag.for_report(report["id"])
        self.assertTrue(spam_report["is_spam"])
        self.assertFalse(spam_report["is_false"])
        self.assertTrue(spam_report["is_flagged"])
        self.assertEqual(spam_report["severity"], "Low")
        self.assertGreaterEqual(len(spam_flags), 2)

        resp_real = self.client.post(
            f"/admin/reports/{report['id']}/edit",
            data={
                "emergency_type": "Medical Emergency",
                "description": (
                    "Urgent! Please help now, the patient is getting worse "
                    "and we need rescue."
                ),
                "next": "/admin/reports",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp_real.status_code, 200)
        self.assertIn(b"Report re-evaluated after edit.", resp_real.data)
        self.assertIn(b"Passed checks", resp_real.data)
        self.assertIn(b"Escalated", resp_real.data)

        with self.app.app_context():
            real_report = EmergencyReport.find_admin_by_id(report["id"])
            real_flags = ReportFlag.for_report(report["id"])
        self.assertFalse(real_report["is_spam"])
        self.assertFalse(real_report["is_false"])
        self.assertFalse(real_report["is_flagged"])
        self.assertTrue(real_report["is_urgent"])
        self.assertTrue(real_report["escalated"])
        self.assertEqual(real_report["auto_severity"], "Critical")
        self.assertEqual(real_report["effective_severity"], "Critical")
        self.assertEqual(real_report["severity"], "Low")
        self.assertEqual(real_flags, [])

    def test_edit_updates_duplicate_status_and_ignores_flagged_reports(self):
        market_tag = uuid.uuid4().hex[:12]
        remote_tag = uuid.uuid4().hex[:12]
        market_location = f"Asan Market {market_tag}"
        remote_location = f"Remote Depot {remote_tag}"
        with self.app.app_context():
            first = EmergencyReport.create(
                user_id=self.user_id,
                emergency_type="Fire",
                severity="High",
                description="Kitchen fire in the main market building with smoke.",
                location=market_location,
                latitude=27.710000,
                longitude=85.310000,
            )
            second = EmergencyReport.create(
                user_id=self.user_id,
                emergency_type="Fire",
                severity="Medium",
                description="Normal market activity with no incident reported.",
                location=market_location,
                latitude=27.710000,
                longitude=85.310000,
            )

            edited = EmergencyReport.update_details(
                report_id=second["id"],
                emergency_type="Fire",
                description="Kitchen fire in the main market building with smoke.",
                window_minutes=60,
                distance_km=1.0,
            )
            cleared = EmergencyReport.update_details(
                report_id=second["id"],
                emergency_type="Medical Emergency",
                description="Medical supplies needed at the community health post.",
                window_minutes=60,
                distance_km=1.0,
            )

            flagged = EmergencyReport.create(
                user_id=self.user_id,
                emergency_type="Fire",
                severity="Low",
                description="Fake fire report at the remote depot for testing.",
                location=remote_location,
                latitude=27.820000,
                longitude=85.420000,
            )
            duplicate_check = EmergencyReport.find_potential_duplicate(
                emergency_type="Fire",
                description="Kitchen fire at the remote depot with heavy smoke.",
                location=remote_location,
                latitude=27.820000,
                longitude=85.420000,
                window_minutes=60,
                distance_km=1.0,
            )

        self.assertTrue(flagged["is_flagged"])
        self.assertTrue(edited["is_duplicate"])
        self.assertEqual(edited["duplicate_of"], first["reference_id"])
        self.assertFalse(cleared["is_duplicate"])
        self.assertIsNone(cleared["duplicate_of"])
        self.assertIsNone(duplicate_check)

    def test_dispatcher_severity_override_and_reset(self):
        report = self._create_report(
            "Other",
            "Low",
            "Minor water leak in the courtyard, no one is hurt.",
            location=f"Override Zone {self.suffix}",
        )
        self.assertEqual(report["effective_severity"], "Low")

        self._login_admin()
        resp = self.client.post(
            f"/admin/reports/{report['id']}/severity",
            data={"severity": "High", "next": "/admin/reports"},
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Report severity override saved.", resp.data)
        self.assertIn(b"Override", resp.data)

        with self.app.app_context():
            overridden = EmergencyReport.find_admin_by_id(report["id"])
        self.assertTrue(overridden["is_overridden"])
        self.assertEqual(overridden["override_severity"], "High")
        self.assertEqual(overridden["override_by"], self.admin_name)
        self.assertEqual(overridden["effective_severity"], "High")
        self.assertEqual(overridden["severity"], "Low")
        self.assertEqual(overridden["auto_severity"], "Low")

        resp_invalid = self.client.post(
            f"/admin/reports/{report['id']}/severity",
            data={"severity": "Extreme", "next": "/admin/reports"},
            follow_redirects=True,
        )
        self.assertEqual(resp_invalid.status_code, 200)
        self.assertIn(b"valid severity level", resp_invalid.data)

        resp_reset = self.client.post(
            f"/admin/reports/{report['id']}/severity",
            data={"severity": "auto", "next": "/admin/reports"},
            follow_redirects=True,
        )
        self.assertEqual(resp_reset.status_code, 200)
        self.assertIn(b"Report severity returned to automatic.", resp_reset.data)

        with self.app.app_context():
            reset = EmergencyReport.find_admin_by_id(report["id"])
        self.assertFalse(reset["is_overridden"])
        self.assertIsNone(reset["override_severity"])
        self.assertEqual(reset["effective_severity"], "Low")

    def test_new_report_routes_require_admin(self):
        resp = self.client.get("/admin/reports/999999/edit")
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp.headers["Location"].endswith("/admin/login"))

        self._login_user()
        resp_user = self.client.get(
            "/admin/reports/999999/edit",
            follow_redirects=True,
        )
        self.assertIn(b"not authorized to access the admin dashboard", resp_user.data)
        resp_user_post = self.client.post(
            "/admin/reports/999999/severity",
            data={"severity": "High"},
            follow_redirects=True,
        )
        self.assertIn(b"not authorized to access the admin dashboard", resp_user_post.data)


if __name__ == "__main__":
    unittest.main()
