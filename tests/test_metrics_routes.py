import unittest
import uuid
from datetime import datetime
from unittest.mock import patch

from app import create_app
from app.controllers.metricscontrollers import _csv_safe
from app.models.Responsetimemetric import ResponseTimeMetric
from app.models.incident_type import IncidentType
from app.models.region import Region
from app.models.user import User
from app.utils.db import get_db_connection


class ResponseTimeMetricsRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testing=True)
        with cls.app.app_context():
            User.ensure_schema()
            ResponseTimeMetric.ensure_schema()

    def setUp(self):
        self.suffix = uuid.uuid4().hex[:8]
        digits = str(int(self.suffix, 16))[:10].ljust(10, "4")
        self.admin_email = f"metrics_admin_{self.suffix}@example.com"
        self.admin_pw = "MetricsAdmin@123"
        self.user_email = f"metrics_user_{self.suffix}@example.com"
        self.user_pw = "MetricsUser@123"
        self.app.config["ADMIN_EMAIL"] = self.admin_email
        self.app.config["ADMIN_PASSWORD"] = self.admin_pw

        self.region_a_name = f"Metrics Region A {self.suffix}"
        self.region_b_name = f"Metrics Region B {self.suffix}"
        self.type_a_name = f"Metrics Type A {self.suffix}"
        self.type_b_name = f"Metrics Type B {self.suffix}"

        with self.app.app_context():
            User.ensure_admin_account(
                email=self.admin_email,
                full_name=f"Metrics Admin {self.suffix}",
                password=self.admin_pw,
            )
            self.user_id = User.create(
                full_name=f"Metrics User {self.suffix}",
                email=self.user_email,
                phone=f"95{digits[:8]}",
                password=self.user_pw,
                role="user",
                is_verified=1,
            )
            self.region_a_id = Region.create(self.region_a_name)
            self.region_b_id = Region.create(self.region_b_name)
            self.type_a_id = IncidentType.create(self.type_a_name)
            self.type_b_id = IncidentType.create(self.type_b_name)

            self.metric_ids = [
                self._create_metric(
                    datetime(2026, 2, 1, 10, 0, 0),
                    datetime(2026, 2, 1, 10, 2, 30),
                    self.region_a_id,
                    self.type_a_id,
                ),
                self._create_metric(
                    datetime(2026, 2, 1, 11, 0, 0),
                    datetime(2026, 2, 1, 11, 5, 0),
                    self.region_a_id,
                    self.type_a_id,
                ),
                self._create_metric(
                    datetime(2026, 2, 2, 9, 0, 0),
                    datetime(2026, 2, 2, 9, 1, 0),
                    self.region_a_id,
                    self.type_a_id,
                ),
                self._create_metric(
                    datetime(2026, 2, 2, 12, 0, 0),
                    datetime(2026, 2, 2, 12, 10, 0),
                    self.region_a_id,
                    self.type_a_id,
                ),
                self._create_metric(
                    datetime(2026, 2, 3, 8, 0, 0),
                    datetime(2026, 2, 3, 8, 7, 30),
                    self.region_a_id,
                    self.type_a_id,
                ),
                self._create_metric(
                    datetime(2026, 2, 1, 14, 0, 0),
                    datetime(2026, 2, 1, 14, 2, 0),
                    self.region_b_id,
                    self.type_a_id,
                ),
                self._create_metric(
                    datetime(2026, 2, 2, 15, 0, 0),
                    datetime(2026, 2, 2, 15, 3, 0),
                    self.region_a_id,
                    self.type_b_id,
                ),
                self._create_metric(
                    datetime(2026, 1, 15, 10, 0, 0),
                    datetime(2026, 1, 15, 10, 1, 0),
                    self.region_a_id,
                    self.type_a_id,
                ),
                self._create_metric(
                    datetime(2026, 2, 2, 13, 0, 0),
                    None,
                    self.region_a_id,
                    self.type_a_id,
                ),
            ]

    def tearDown(self):
        with self.app.app_context():
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM response_time_metrics "
                        "WHERE region_id IN (%s, %s) "
                        "OR incident_type_id IN (%s, %s)",
                        (
                            self.region_a_id,
                            self.region_b_id,
                            self.type_a_id,
                            self.type_b_id,
                        ),
                    )
                    cursor.execute(
                        "DELETE FROM regions WHERE id IN (%s, %s)",
                        (self.region_a_id, self.region_b_id),
                    )
                    cursor.execute(
                        "DELETE FROM incident_types WHERE id IN (%s, %s)",
                        (self.type_a_id, self.type_b_id),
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

    def _create_metric(
        self, reported_at, responded_at, region_id=None, type_id=None
    ):
        metric_id = ResponseTimeMetric.create(
            region_id or self.region_a_id,
            type_id or self.type_a_id,
            reported_at,
            responded_at,
        )
        self.assertIsNotNone(metric_id)
        return metric_id

    def _login_admin(self, client):
        response = client.post(
            "/admin/login",
            data={"email": self.admin_email, "password": self.admin_pw},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin panel", response.data)

    def _login_user(self, client):
        response = client.post(
            "/login",
            data={"identity": self.user_email, "password": self.user_pw},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)

    def _filtered_query(self, extra=""):
        query = (
            "start=2026-02-01&end=2026-02-03"
            f"&region_id={self.region_a_id}&type_id={self.type_a_id}"
        )
        if extra:
            query = f"{query}&{extra}"
        return query

    def _assert_filtered_summary(self, summary):
        self.assertEqual(summary["count"], 5)
        self.assertEqual(summary["average_seconds"], 312)
        self.assertEqual(summary["average_display"], "05:12")
        self.assertEqual(summary["median_seconds"], 300)
        self.assertEqual(summary["median_display"], "05:00")
        self.assertEqual(summary["p90_seconds"], 540)
        self.assertEqual(summary["p90_display"], "09:00")
        self.assertEqual(summary["fastest_seconds"], 60)
        self.assertEqual(summary["fastest_display"], "01:00")
        self.assertEqual(summary["slowest_seconds"], 600)
        self.assertEqual(summary["slowest_display"], "10:00")
        self.assertEqual(summary["group"], "day")
        self.assertEqual(
            summary["labels"],
            ["2026-02-01", "2026-02-02", "2026-02-03"],
        )
        self.assertEqual(summary["values"], [225, 330, 450])
        self.assertEqual(
            [item["average_display"] for item in summary["trend"]],
            ["03:45", "05:30", "07:30"],
        )
        self.assertEqual(
            [item["count"] for item in summary["trend"]],
            [2, 2, 1],
        )
        self.assertEqual(len(summary["by_region"]), 1)
        self.assertEqual(
            summary["by_region"][0]["name"], self.region_a_name
        )
        self.assertEqual(summary["by_region"][0]["count"], 5)
        self.assertEqual(summary["by_region"][0]["share"], 100.0)
        self.assertEqual(len(summary["by_incident_type"]), 1)
        self.assertEqual(
            summary["by_incident_type"][0]["name"], self.type_a_name
        )
        self.assertEqual(len(summary["recent"]), 5)
        self.assertEqual(
            summary["recent"][0]["response_display"], "07:30"
        )
        self.assertEqual(
            summary["recent"][0]["region_name"], self.region_a_name
        )
        self.assertEqual(
            summary["recent"][0]["incident_type_name"], self.type_a_name
        )
        self.assertEqual(
            summary["recent"][0]["reported_at"], "2026-02-03 08:00"
        )
        self.assertEqual(
            summary["recent"][0]["responded_at"], "2026-02-03 08:07"
        )

    def test_metrics_page_access_control(self):
        anonymous = self.app.test_client()
        response = anonymous.get("/admin/metrics/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login", response.headers["Location"])

        user_client = self.app.test_client()
        self._login_user(user_client)
        response = user_client.get(
            "/admin/metrics/", follow_redirects=True
        )
        self.assertIn(
            b"not authorized to access the admin dashboard", response.data
        )
        self.assertNotIn(b"Response time analytics", response.data)

        admin_client = self.app.test_client()
        self._login_admin(admin_client)
        response = admin_client.get("/admin/metrics/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Response time analytics", response.data)
        self.assertIn(b'id="filters"', response.data)
        self.assertIn(
            b'data-summary-url="/admin/metrics/api/summary"',
            response.data,
        )
        self.assertIn(
            b'data-export-url="/admin/metrics/export"',
            response.data,
        )

    def test_metrics_page_renders_filtered_summary_and_controls(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            f"/admin/metrics/?{self._filtered_query()}"
        )
        self.assertEqual(response.status_code, 200)
        html = response.data

        self.assertIn(b"Response time analytics", html)
        self.assertIn(b'href="/admin/metrics/"', html)
        self.assertIn(b"Response times", html)
        self.assertIn(b"Apply filters", html)
        self.assertIn(b"Export CSV", html)
        self.assertIn(b"Export PDF", html)
        self.assertIn(b"Average response time trend", html)
        self.assertIn(b"Response overview", html)
        self.assertIn(b"Recent incidents", html)
        self.assertIn(self.region_a_name.encode(), html)
        self.assertIn(self.type_a_name.encode(), html)
        self.assertIn(self.region_b_name.encode(), html)
        self.assertIn(self.type_b_name.encode(), html)
        self.assertIn(b'id="metric-average">05:12<', html)
        self.assertIn(b'id="metric-count">5<', html)
        self.assertIn(b'id="metric-fastest">01:00<', html)
        self.assertIn(b'id="metric-slowest">10:00<', html)
        self.assertIn(b'id="metric-median">05:00<', html)
        self.assertIn(b'id="metric-p90">09:00<', html)
        self.assertIn(b'value="2026-02-01"', html)
        self.assertIn(b'value="2026-02-03"', html)
        self.assertIn(b'<option value="day" selected>', html)
        self.assertIn(
            f'<option value="{self.region_a_id}" selected>'.encode(),
            html,
        )
        self.assertIn(
            f'<option value="{self.type_a_id}" selected>'.encode(),
            html,
        )
        self.assertIn(b"<td>2026-02-01</td>", html)
        self.assertIn(b"<td>03:45</td>", html)
        self.assertIn(b"2026-02-03 08:00", html)
        self.assertNotIn(b"Response time metrics could not be loaded", html)
        self.assertNotIn(b"Check the selected filters.", html)

    def test_metrics_page_shows_empty_state_for_range_without_data(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            "/admin/metrics/?start=2030-01-01&end=2030-01-02"
            f"&region_id={self.region_a_id}&type_id={self.type_a_id}"
        )
        self.assertEqual(response.status_code, 200)
        html = response.data
        self.assertIn(b'id="metric-average">--:--<', html)
        self.assertIn(b'id="metric-count">0<', html)
        self.assertIn(b'id="chart-empty">', html)
        self.assertIn(b"No chart data yet", html)
        self.assertIn(b"No incidents match these filters", html)
        self.assertIn(b"No trend data matches these filters.", html)
        self.assertIn(b"No regional data matches these filters.", html)
        self.assertIn(b"No incident type data matches these filters.", html)
        self.assertIn(b"No completed incidents match these filters.", html)

    def test_metrics_page_displays_filter_validation_errors(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            "/admin/metrics/?start=02-01-2026"
            f"&region_id={self.region_a_id}&type_id={self.type_a_id}"
        )
        self.assertEqual(response.status_code, 200)
        html = response.data
        self.assertIn(b"Check the selected filters.", html)
        self.assertIn(b"Start date must use YYYY-MM-DD.", html)
        self.assertIn(b'id="metric-average">--:--<', html)

    def test_metrics_page_handles_database_failure(self):
        client = self.app.test_client()
        self._login_admin(client)
        with patch(
            "app.controllers.metricscontrollers.ResponseTimeMetric.summarize",
            side_effect=RuntimeError("database down"),
        ):
            response = client.get(
                f"/admin/metrics/?{self._filtered_query()}"
            )
        self.assertEqual(response.status_code, 200)
        html = response.data
        self.assertIn(
            b"Response time metrics could not be loaded from MySQL.", html
        )
        self.assertIn(b'id="metric-average">--:--<', html)
        self.assertNotIn(b'id="metric-count">5<', html)

    def test_metrics_page_handles_filter_option_load_failure(self):
        client = self.app.test_client()
        self._login_admin(client)
        with patch(
            "app.controllers.metricscontrollers.Region.all_by_name",
            side_effect=RuntimeError("database down"),
        ):
            response = client.get(
                f"/admin/metrics/?{self._filtered_query()}"
            )
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            b"Response time filters could not be loaded from MySQL.",
            response.data,
        )

    def test_summary_api_access_control(self):
        anonymous = self.app.test_client()
        response = anonymous.get("/admin/metrics/api/summary")
        self.assertEqual(response.status_code, 401)
        self.assertTrue(response.is_json)
        self.assertEqual(
            response.get_json(),
            {"error": "Admin authentication required."},
        )

        user_client = self.app.test_client()
        self._login_user(user_client)
        response = user_client.get("/admin/metrics/api/summary")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.get_json(),
            {"error": "Administrator access required."},
        )

        invalid_client = self.app.test_client()
        with invalid_client.session_transaction() as session:
            session["user_id"] = 999999999
            session["user_role"] = "user"
            session["auth_portal"] = "user"
        response = invalid_client.get("/admin/metrics/api/summary")
        self.assertEqual(response.status_code, 401)

        admin_client = self.app.test_client()
        self._login_admin(admin_client)
        response = admin_client.get(
            f"/admin/metrics/api/summary?{self._filtered_query()}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.is_json)

    def test_summary_api_returns_filtered_metrics_and_filter_payload(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            f"/admin/metrics/api/summary?{self._filtered_query()}"
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self._assert_filtered_summary(payload)
        self.assertEqual(
            payload["filters"],
            {
                "start": "2026-02-01",
                "end": "2026-02-03",
                "region_id": self.region_a_id,
                "type_id": self.type_a_id,
                "group": "day",
            },
        )
        self.assertTrue(payload["generated_at"])

    def test_summary_api_alias_returns_same_metrics(self):
        client = self.app.test_client()
        self._login_admin(client)
        query = self._filtered_query("group=month")
        summary = client.get(
            f"/admin/metrics/api/summary?{query}"
        ).get_json()
        data = client.get(f"/admin/metrics/api/data?{query}").get_json()

        self.assertEqual(summary["count"], data["count"])
        self.assertEqual(summary["average_display"], data["average_display"])
        self.assertEqual(summary["trend"], data["trend"])
        self.assertEqual(summary["by_region"], data["by_region"])
        self.assertEqual(
            summary["by_incident_type"], data["by_incident_type"]
        )
        self.assertEqual(summary["recent"], data["recent"])
        self.assertEqual(data["group"], "month")
        self.assertEqual(data["filters"]["group"], "month")
        self.assertEqual(data["labels"], ["2026-02"])
        self.assertEqual(data["values"], [312])

    def test_summary_api_swaps_reversed_dates_and_falls_back_group(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            "/admin/metrics/api/summary?start=2026-02-03&end=2026-02-01"
            f"&region_id={self.region_a_id}&type_id={self.type_a_id}"
            "&group=year"
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["filters"]["start"], "2026-02-01")
        self.assertEqual(payload["filters"]["end"], "2026-02-03")
        self.assertEqual(payload["filters"]["group"], "day")
        self.assertEqual(payload["count"], 5)
        self.assertEqual(payload["average_display"], "05:12")

    def test_summary_api_rejects_invalid_filters(self):
        client = self.app.test_client()
        self._login_admin(client)

        response = client.get(
            "/admin/metrics/api/summary?start=02-01-2026&end=2026-02-03"
        )
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertIn("Start date must use YYYY-MM-DD.", payload["errors"])

        response = client.get(
            "/admin/metrics/api/summary?region_id=abc&type_id=xyz"
        )
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertIn("Region filter is invalid.", payload["errors"])
        self.assertIn("Incident type filter is invalid.", payload["errors"])

    def test_summary_api_supports_week_and_month_grouping(self):
        client = self.app.test_client()
        self._login_admin(client)

        weekly = client.get(
            f"/admin/metrics/api/summary?{self._filtered_query('group=week')}"
        ).get_json()
        self.assertEqual(weekly["group"], "week")
        self.assertEqual(weekly["labels"], ["2026-W05", "2026-W06"])
        self.assertEqual(weekly["values"], [225, 370])
        self.assertEqual(
            [item["average_display"] for item in weekly["trend"]],
            ["03:45", "06:10"],
        )

        monthly = client.get(
            f"/admin/metrics/api/summary?{self._filtered_query('group=month')}"
        ).get_json()
        self.assertEqual(monthly["labels"], ["2026-02"])
        self.assertEqual(monthly["values"], [312])
        self.assertEqual(monthly["count"], 5)

    def test_summary_api_groups_breakdowns_across_region_and_type(self):
        client = self.app.test_client()
        self._login_admin(client)

        by_region = client.get(
            "/admin/metrics/api/summary?start=2026-02-01&end=2026-02-03"
            f"&region_id={self.region_a_id}"
        ).get_json()
        self.assertEqual(by_region["count"], 6)
        self.assertEqual(by_region["average_seconds"], 290)
        self.assertEqual(by_region["average_display"], "04:50")
        self.assertEqual(len(by_region["by_incident_type"]), 2)
        type_counts = {
            item["name"]: (item["count"], item["average_display"])
            for item in by_region["by_incident_type"]
        }
        self.assertEqual(type_counts[self.type_a_name], (5, "05:12"))
        self.assertEqual(type_counts[self.type_b_name], (1, "03:00"))
        shares = {
            item["name"]: item["share"]
            for item in by_region["by_incident_type"]
        }
        self.assertEqual(shares[self.type_a_name], 83.3)
        self.assertEqual(shares[self.type_b_name], 16.7)

        by_type = client.get(
            "/admin/metrics/api/summary?start=2026-02-01&end=2026-02-03"
            f"&type_id={self.type_a_id}"
        ).get_json()
        self.assertEqual(by_type["count"], 6)
        self.assertEqual(by_type["average_display"], "04:40")
        region_counts = {
            item["name"]: (item["count"], item["average_display"])
            for item in by_type["by_region"]
        }
        self.assertEqual(region_counts[self.region_a_name], (5, "05:12"))
        self.assertEqual(region_counts[self.region_b_name], (1, "02:00"))

    def test_summary_api_empty_range_returns_safe_defaults(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            "/admin/metrics/api/summary?start=2030-01-01&end=2030-01-02"
            f"&region_id={self.region_a_id}&type_id={self.type_a_id}"
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["average_display"], "--:--")
        self.assertEqual(payload["fastest_display"], "--:--")
        self.assertEqual(payload["slowest_display"], "--:--")
        self.assertEqual(payload["median_display"], "--:--")
        self.assertEqual(payload["p90_display"], "--:--")
        self.assertEqual(payload["trend"], [])
        self.assertEqual(payload["by_region"], [])
        self.assertEqual(payload["by_incident_type"], [])
        self.assertEqual(payload["recent"], [])

    def test_summary_api_handles_database_failure(self):
        client = self.app.test_client()
        self._login_admin(client)
        with patch(
            "app.controllers.metricscontrollers.ResponseTimeMetric.summarize",
            side_effect=RuntimeError("database down"),
        ):
            response = client.get(
                f"/admin/metrics/api/summary?{self._filtered_query()}"
            )
        self.assertEqual(response.status_code, 503)
        self.assertTrue(response.is_json)
        self.assertEqual(
            response.get_json(),
            {"error": "Could not load response time metrics."},
        )

    def test_export_access_control(self):
        anonymous = self.app.test_client()
        response = anonymous.get("/admin/metrics/export?format=csv")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login", response.headers["Location"])

        user_client = self.app.test_client()
        self._login_user(user_client)
        response = user_client.get("/admin/metrics/export?format=csv")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard", response.headers["Location"])

        admin_client = self.app.test_client()
        self._login_admin(admin_client)
        response = admin_client.get(
            f"/admin/metrics/export?format=csv&{self._filtered_query()}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")

    def test_csv_export_contains_summary_trend_and_details(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            f"/admin/metrics/export?format=csv&{self._filtered_query()}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")
        self.assertIn(
            "attachment; filename=response_time_metrics.csv",
            response.headers["Content-Disposition"],
        )
        self.assertTrue(response.data.startswith(b"\xef\xbb\xbf"))

        text = response.data.decode("utf-8-sig")
        lines = text.splitlines()
        self.assertIn("Response time metrics", lines)
        self.assertIn("Generated at,", text)
        self.assertIn("From,2026-02-01,To,2026-02-03", lines)
        self.assertIn(f"Region,{self.region_a_name}", lines)
        self.assertIn(f"Incident type,{self.type_a_name}", lines)
        self.assertIn("Group by,day", lines)
        self.assertIn("Summary", lines)
        self.assertIn("Total incidents,5", lines)
        self.assertIn("Average response time (mm:ss),05:12", lines)
        self.assertIn("Average response time (seconds),312", lines)
        self.assertIn("Fastest response (mm:ss),01:00", lines)
        self.assertIn("Slowest response (mm:ss),10:00", lines)
        self.assertIn("Median response (mm:ss),05:00", lines)
        self.assertIn("90th percentile (mm:ss),09:00", lines)
        self.assertIn("Period,Incidents,Average (mm:ss),Average (seconds)", lines)
        self.assertIn("2026-02-01,2,03:45,225", lines)
        self.assertIn("2026-02-02,2,05:30,330", lines)
        self.assertIn("2026-02-03,1,07:30,450", lines)
        self.assertIn("Region,Incidents,Average (mm:ss),Average (seconds),Share (%)", lines)
        self.assertIn(f"{self.region_a_name},5,05:12,312,100.0", lines)
        self.assertIn("Incident type,Incidents,Average (mm:ss),Average (seconds),Share (%)", lines)
        self.assertIn(f"{self.type_a_name},5,05:12,312,100.0", lines)
        self.assertIn(
            "Reported at,Responded at,Region,Incident type,"
            "Response (mm:ss),Response (seconds)",
            lines,
        )
        self.assertIn(
            f"2026-02-03 08:00:00,2026-02-03 08:07:30,"
            f"{self.region_a_name},{self.type_a_name},07:30,450",
            lines,
        )
        self.assertIn(
            f"2026-02-02 12:00:00,2026-02-02 12:10:00,"
            f"{self.region_a_name},{self.type_a_name},10:00,600",
            lines,
        )

    def test_csv_export_empty_range_marks_no_data(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            "/admin/metrics/export?format=csv&start=2030-01-01"
            f"&end=2030-01-02&region_id={self.region_a_id}"
            f"&type_id={self.type_a_id}"
        )
        self.assertEqual(response.status_code, 200)
        lines = response.data.decode("utf-8-sig").splitlines()
        self.assertIn("Total incidents,0", lines)
        self.assertIn("Average response time (mm:ss),--:--", lines)
        self.assertIn("No data,,,", lines)
        self.assertIn("No incidents match these filters.,,,,,", lines)

    def test_export_rejects_invalid_format_and_filters(self):
        client = self.app.test_client()
        self._login_admin(client)

        response = client.get("/admin/metrics/export?format=xml")
        self.assertEqual(response.status_code, 400)
        self.assertIn(
            b"Unsupported export format. Use csv or pdf.",
            response.data,
        )

        response = client.get(
            "/admin/metrics/export?format=csv&start=not-a-date"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Start date must use YYYY-MM-DD.", response.data)

        response = client.get(
            "/admin/metrics/export?format=csv&region_id=abc&type_id=xyz"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Region filter is invalid.", response.data)
        self.assertIn(b"Incident type filter is invalid.", response.data)

    def test_export_reversed_dates_are_swapped(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            "/admin/metrics/export?format=csv&start=2026-02-03"
            f"&end=2026-02-01&region_id={self.region_a_id}"
            f"&type_id={self.type_a_id}"
        )
        self.assertEqual(response.status_code, 200)
        text = response.data.decode("utf-8-sig")
        self.assertIn("From,2026-02-01,To,2026-02-03", text)
        self.assertIn("Total incidents,5", text)

    def test_export_handles_database_failure(self):
        client = self.app.test_client()
        self._login_admin(client)
        with patch(
            "app.controllers.metricscontrollers.ResponseTimeMetric.list_detailed",
            side_effect=RuntimeError("database down"),
        ):
            response = client.get(
                f"/admin/metrics/export?format=csv&{self._filtered_query()}"
            )
        self.assertEqual(response.status_code, 503)
        self.assertIn(
            b"Could not export response time metrics.", response.data
        )

    def test_pdf_export_returns_pdf_or_missing_dependency_message(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get(
            f"/admin/metrics/export?format=pdf&{self._filtered_query()}"
        )
        if response.status_code == 200:
            self.assertEqual(response.mimetype, "application/pdf")
            self.assertIn(
                "attachment; filename=response_time_metrics.pdf",
                response.headers["Content-Disposition"],
            )
            self.assertTrue(response.data.startswith(b"%PDF"))
        else:
            self.assertEqual(response.status_code, 503)
            self.assertIn(b"PDF export needs the reportlab package.", response.data)

    def test_csv_safe_prefixes_formula_cells(self):
        self.assertEqual(_csv_safe(None), "")
        self.assertEqual(_csv_safe("Kathmandu"), "Kathmandu")
        self.assertEqual(_csv_safe("=1+1"), "'=1+1")
        self.assertEqual(_csv_safe("+SUM(A1)"), "'+SUM(A1)")
        self.assertEqual(_csv_safe("-2"), "'-2")
        self.assertEqual(_csv_safe("@A1"), "'@A1")

    def test_admin_dashboard_shows_response_time_card_and_link(self):
        client = self.app.test_client()
        self._login_admin(client)
        response = client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 200)
        html = response.data
        self.assertIn(b"Response time metrics", html)
        self.assertIn(b"30-day average response time", html)
        self.assertIn(b'href="/admin/metrics/"', html)
        self.assertIn(b"Response times", html)
        self.assertIn(b"admin-dash-grid", html)

    def test_admin_dashboard_survives_response_time_query_failure(self):
        client = self.app.test_client()
        self._login_admin(client)
        with patch(
            "app.controllers.admincontroller.ResponseTimeMetric.summarize",
            side_effect=RuntimeError("database down"),
        ):
            response = client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"30-day average response time", response.data)
        self.assertIn(b"--:--", response.data)
