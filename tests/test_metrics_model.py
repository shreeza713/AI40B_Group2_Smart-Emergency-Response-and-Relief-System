"""Unit and MySQL tests for the response-time metric models."""

import unittest
import uuid
from datetime import date, datetime

from app import create_app
from app.models.Responsetimemetric import (
    DEFAULT_INCIDENT_TYPES,
    DEFAULT_REGIONS,
    ResponseTimeMetric,
    _coerce_datetime,
    _response_seconds,
    format_duration,
    parse_date,
)
from app.models.incident_type import IncidentType
from app.models.metricsbase import MetricsBaseModel
from app.models.metricsbase import BaseModel as MetricsBaseAlias
from app.models.metricsmodel import MetricsModel
from app.models.region import Region


class ResponseTimeHelperTests(unittest.TestCase):
    def test_format_duration_handles_none_zero_and_minutes(self):
        self.assertEqual(format_duration(None), "--:--")
        self.assertEqual(format_duration(0), "00:00")
        self.assertEqual(format_duration(65), "01:05")
        self.assertEqual(format_duration(312.4), "05:12")
        self.assertEqual(format_duration(-5), "00:00")

    def test_parse_date_accepts_only_iso_dates(self):
        self.assertIsNone(parse_date(""))
        self.assertIsNone(parse_date("   "))
        self.assertIsNone(parse_date("2026-13-01"))
        self.assertIsNone(parse_date("01/02/2026"))
        self.assertEqual(parse_date("2026-02-01"), date(2026, 2, 1))
        self.assertEqual(parse_date(" 2026-02-01 "), date(2026, 2, 1))

    def test_coerce_datetime_parses_supported_formats(self):
        self.assertIsNone(_coerce_datetime(None))
        self.assertIsNone(_coerce_datetime(""))
        self.assertEqual(
            _coerce_datetime(date(2026, 2, 1)),
            datetime(2026, 2, 1, 0, 0),
        )
        self.assertEqual(
            _coerce_datetime("2026-02-01 10:30:00"),
            datetime(2026, 2, 1, 10, 30),
        )
        self.assertEqual(
            _coerce_datetime("2026-02-01T10:30:00"),
            datetime(2026, 2, 1, 10, 30),
        )
        self.assertEqual(
            _coerce_datetime("2026-02-01"),
            datetime(2026, 2, 1, 0, 0),
        )
        with self.assertRaises(ValueError):
            _coerce_datetime("not-a-date")

    def test_response_seconds_clamps_negative_values(self):
        start = datetime(2026, 2, 1, 10, 0, 0)
        self.assertIsNone(_response_seconds(start, None))
        self.assertEqual(
            _response_seconds(start, datetime(2026, 2, 1, 10, 2, 30)),
            150,
        )
        self.assertEqual(
            _response_seconds(start, datetime(2026, 2, 1, 9, 59, 0)),
            0,
        )

    def test_period_keys_group_by_day_week_and_month(self):
        value = datetime(2026, 2, 1, 10, 0, 0)
        self.assertEqual(ResponseTimeMetric._period_key(value, "day"), "2026-02-01")
        self.assertEqual(ResponseTimeMetric._period_key(value, "week"), "2026-W05")
        self.assertEqual(ResponseTimeMetric._period_key(value, "month"), "2026-02")
        next_day = datetime(2026, 2, 2, 8, 0, 0)
        self.assertEqual(ResponseTimeMetric._period_key(next_day, "week"), "2026-W06")

    def test_metrics_base_alias_matches_base_model(self):
        self.assertIs(MetricsBaseAlias, MetricsBaseModel)
        self.assertEqual(ResponseTimeMetric.table_name, "response_time_metrics")


class ResponseTimeMetricDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testing=True)
        with cls.app.app_context():
            ResponseTimeMetric.ensure_schema()

    def setUp(self):
        self.suffix = uuid.uuid4().hex[:8]
        self.region_name = f"Metric Region {self.suffix}"
        self.other_region_name = f"Metric Region B {self.suffix}"
        self.type_name = f"Metric Type {self.suffix}"
        self.other_type_name = f"Metric Type B {self.suffix}"
        self.metric_ids = []
        self.region_ids = []
        self.type_ids = []

        with self.app.app_context():
            self.region_id = Region.create(self.region_name)
            self.other_region_id = Region.create(self.other_region_name)
            self.type_id = IncidentType.create(self.type_name)
            self.other_type_id = IncidentType.create(self.other_type_name)
            self.region_ids = [self.region_id, self.other_region_id]
            self.type_ids = [self.type_id, self.other_type_id]

            self.m1 = ResponseTimeMetric.create(
                self.region_id,
                self.type_id,
                datetime(2026, 2, 1, 10, 0),
                datetime(2026, 2, 1, 10, 2, 30),
            )
            self.m2 = ResponseTimeMetric.create(
                self.region_id,
                self.type_id,
                datetime(2026, 2, 1, 12, 0),
                datetime(2026, 2, 1, 12, 5, 0),
            )
            self.m3 = ResponseTimeMetric.create(
                self.region_id,
                self.type_id,
                datetime(2026, 2, 2, 8, 0),
                datetime(2026, 2, 2, 8, 1, 0),
            )
            self.m4 = ResponseTimeMetric.create(
                self.region_id,
                self.type_id,
                datetime(2026, 2, 2, 14, 0),
                datetime(2026, 2, 2, 14, 10, 0),
            )
            self.m5 = ResponseTimeMetric.create(
                self.region_id,
                self.type_id,
                datetime(2026, 2, 3, 9, 0),
                datetime(2026, 2, 3, 9, 7, 30),
            )
            self.m6 = ResponseTimeMetric.create(
                self.other_region_id,
                self.type_id,
                datetime(2026, 2, 3, 10, 0),
                datetime(2026, 2, 3, 10, 2, 0),
            )
            self.m7 = ResponseTimeMetric.create(
                self.region_id,
                self.other_type_id,
                datetime(2026, 2, 3, 11, 0),
                datetime(2026, 2, 3, 11, 3, 0),
            )
            self.m8 = ResponseTimeMetric.create(
                self.region_id,
                self.type_id,
                datetime(2026, 1, 15, 9, 0),
                datetime(2026, 1, 15, 9, 1, 0),
            )
            self.m9 = ResponseTimeMetric.create(
                self.region_id,
                self.type_id,
                datetime(2026, 2, 3, 12, 0),
                None,
            )
            self.metric_ids = [
                self.m1,
                self.m2,
                self.m3,
                self.m4,
                self.m5,
                self.m6,
                self.m7,
                self.m8,
                self.m9,
            ]

    def tearDown(self):
        with self.app.app_context():
            from app.utils.db import Database

            if self.metric_ids:
                placeholders = ", ".join(["%s"] * len(self.metric_ids))
                Database.execute(
                    f"DELETE FROM response_time_metrics WHERE id IN ({placeholders})",
                    tuple(self.metric_ids),
                )
            if self.region_ids:
                placeholders = ", ".join(["%s"] * len(self.region_ids))
                Database.execute(
                    f"DELETE FROM regions WHERE id IN ({placeholders})",
                    tuple(self.region_ids),
                )
            if self.type_ids:
                placeholders = ", ".join(["%s"] * len(self.type_ids))
                Database.execute(
                    f"DELETE FROM incident_types WHERE id IN ({placeholders})",
                    tuple(self.type_ids),
                )

    def test_ensure_schema_is_idempotent(self):
        with self.app.app_context():
            ResponseTimeMetric.ensure_schema()
            ResponseTimeMetric.ensure_schema()
            row = ResponseTimeMetric.filtered(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                region_id=self.region_id,
                incident_type_id=self.type_id,
            )
        self.assertEqual(len(row), 5)

    def test_region_and_incident_type_create_trim_and_deduplicate(self):
        with self.app.app_context():
            same_region = Region.create(f"  {self.region_name}  ")
            same_type = IncidentType.create(f"  {self.type_name}  ")
            with self.assertRaises(ValueError):
                Region.create("   ")
            with self.assertRaises(ValueError):
                IncidentType.create("")

        self.assertEqual(same_region, self.region_id)
        self.assertEqual(same_type, self.type_id)

    def test_lookup_models_list_rows_by_name(self):
        with self.app.app_context():
            regions = Region.all_by_name()
            types = IncidentType.all_by_name()

        region_names = [row["name"] for row in regions]
        type_names = [row["name"] for row in types]
        self.assertIn(self.region_name, region_names)
        self.assertIn(self.other_region_name, region_names)
        self.assertIn(self.type_name, type_names)
        self.assertEqual(region_names, sorted(region_names, key=str.casefold))
        self.assertEqual(type_names, sorted(type_names, key=str.casefold))

    def test_create_validates_required_fields(self):
        with self.app.app_context():
            with self.assertRaises(ValueError):
                ResponseTimeMetric.create(None, self.type_id, datetime(2026, 2, 1, 9, 0))
            with self.assertRaises(ValueError):
                ResponseTimeMetric.create(self.region_id, None, datetime(2026, 2, 1, 9, 0))
            with self.assertRaises(ValueError):
                ResponseTimeMetric.create(self.region_id, self.type_id, None)

    def test_filtered_applies_date_region_type_and_excludes_open_incidents(self):
        with self.app.app_context():
            rows = ResponseTimeMetric.filtered(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                region_id=self.region_id,
                incident_type_id=self.type_id,
            )

        self.assertEqual(
            [row["id"] for row in rows],
            [self.m1, self.m2, self.m3, self.m4, self.m5],
        )
        self.assertEqual(
            [row["response_seconds"] for row in rows],
            [150, 300, 60, 600, 450],
        )
        self.assertNotIn(self.m8, [row["id"] for row in rows])
        self.assertNotIn(self.m9, [row["id"] for row in rows])

    def test_list_detailed_joins_names_and_orders_newest_first(self):
        with self.app.app_context():
            rows = ResponseTimeMetric.list_detailed(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                limit=3,
            )
            all_rows = ResponseTimeMetric.list_detailed(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
            )

        self.assertEqual([row["id"] for row in rows], [self.m7, self.m6, self.m5])
        self.assertEqual(rows[0]["region_name"], self.region_name)
        self.assertEqual(rows[0]["incident_type_name"], self.other_type_name)
        self.assertEqual(rows[0]["response_display"], "03:00")
        self.assertEqual(len(all_rows), 7)
        self.assertEqual(all_rows[-1]["id"], self.m1)

    def test_summarize_filtered_region_and_type(self):
        with self.app.app_context():
            summary = ResponseTimeMetric.summarize(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                region_id=self.region_id,
                incident_type_id=self.type_id,
                group="day",
            )

        self.assertEqual(summary["count"], 5)
        self.assertEqual(summary["average_seconds"], 312)
        self.assertEqual(summary["average_display"], "05:12")
        self.assertEqual(summary["fastest_display"], "01:00")
        self.assertEqual(summary["slowest_display"], "10:00")
        self.assertEqual(summary["median_display"], "05:00")
        self.assertEqual(summary["p90_seconds"], 540)
        self.assertEqual(summary["p90_display"], "09:00")
        self.assertEqual(summary["labels"], ["2026-02-01", "2026-02-02", "2026-02-03"])
        self.assertEqual(
            summary["trend"],
            [
                {
                    "period": "2026-02-01",
                    "count": 2,
                    "average_seconds": 225,
                    "average_display": "03:45",
                },
                {
                    "period": "2026-02-02",
                    "count": 2,
                    "average_seconds": 330,
                    "average_display": "05:30",
                },
                {
                    "period": "2026-02-03",
                    "count": 1,
                    "average_seconds": 450,
                    "average_display": "07:30",
                },
            ],
        )

    def test_summarize_groups_week_and_month_buckets(self):
        with self.app.app_context():
            week = ResponseTimeMetric.summarize(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                region_id=self.region_id,
                incident_type_id=self.type_id,
                group="week",
            )
            month = ResponseTimeMetric.summarize(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                region_id=self.region_id,
                incident_type_id=self.type_id,
                group="month",
            )

        self.assertEqual(week["labels"], ["2026-W05", "2026-W06"])
        self.assertEqual([item["count"] for item in week["trend"]], [2, 3])
        self.assertEqual(week["trend"][1]["average_display"], "06:10")
        self.assertEqual(month["labels"], ["2026-02"])
        self.assertEqual(month["trend"][0]["count"], 5)
        self.assertEqual(month["trend"][0]["average_display"], "05:12")

    def test_summarize_builds_region_and_type_breakdowns(self):
        with self.app.app_context():
            summary = ResponseTimeMetric.summarize(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                group="day",
            )

        self.assertEqual(summary["count"], 7)
        self.assertEqual(summary["average_seconds"], 266)
        self.assertEqual(summary["average_display"], "04:26")
        self.assertEqual(summary["median_display"], "03:00")
        self.assertEqual(summary["p90_display"], "08:30")
        self.assertEqual(summary["fastest_display"], "01:00")
        self.assertEqual(summary["slowest_display"], "10:00")

        regions = summary["by_region"]
        self.assertEqual([item["name"] for item in regions], [self.region_name, self.other_region_name])
        self.assertEqual(regions[0]["count"], 6)
        self.assertEqual(regions[0]["average_seconds"], 290)
        self.assertEqual(regions[0]["average_display"], "04:50")
        self.assertEqual(regions[0]["share"], 85.7)
        self.assertEqual(regions[1]["count"], 1)
        self.assertEqual(regions[1]["average_display"], "02:00")
        self.assertEqual(regions[1]["share"], 14.3)

        types = summary["by_incident_type"]
        self.assertEqual([item["name"] for item in types], [self.type_name, self.other_type_name])
        self.assertEqual(types[0]["count"], 6)
        self.assertEqual(types[0]["average_seconds"], 280)
        self.assertEqual(types[0]["average_display"], "04:40")
        self.assertEqual(types[1]["count"], 1)
        self.assertEqual(types[1]["average_display"], "03:00")
        self.assertEqual(types[1]["share"], 14.3)

    def test_summarize_includes_recent_rows_newest_first(self):
        with self.app.app_context():
            summary = ResponseTimeMetric.summarize(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                group="day",
            )

        recent = summary["recent"]
        self.assertEqual(len(recent), 7)
        self.assertEqual([item["id"] for item in recent[:3]], [self.m7, self.m6, self.m5])
        self.assertEqual(recent[0]["region_name"], self.region_name)
        self.assertEqual(recent[0]["incident_type_name"], self.other_type_name)
        self.assertEqual(recent[0]["response_display"], "03:00")
        self.assertRegex(recent[0]["reported_at"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
        self.assertRegex(recent[0]["responded_at"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")

    def test_summarize_empty_range_returns_safe_defaults(self):
        with self.app.app_context():
            summary = ResponseTimeMetric.summarize(
                start=date(2030, 1, 1),
                end=date(2030, 1, 2),
                group="week",
            )

        self.assertEqual(summary["count"], 0)
        self.assertIsNone(summary["average_seconds"])
        self.assertEqual(summary["average_display"], "--:--")
        self.assertEqual(summary["fastest_display"], "--:--")
        self.assertEqual(summary["slowest_display"], "--:--")
        self.assertEqual(summary["trend"], [])
        self.assertEqual(summary["by_region"], [])
        self.assertEqual(summary["by_incident_type"], [])
        self.assertEqual(summary["recent"], [])
        self.assertEqual(summary["group"], "week")
        self.assertEqual(ResponseTimeMetric.empty_summary("month")["group"], "month")
        self.assertEqual(ResponseTimeMetric.empty_summary("invalid")["group"], "day")

    def test_seed_reference_data_inserts_defaults_without_duplicates(self):
        with self.app.app_context():
            ResponseTimeMetric.seed_reference_data()
            ResponseTimeMetric.seed_reference_data()
            regions = {row["name"] for row in Region.all_by_name()}
            types = {row["name"] for row in IncidentType.all_by_name()}

        for name in DEFAULT_REGIONS:
            self.assertIn(name, regions)
        for name in DEFAULT_INCIDENT_TYPES:
            self.assertIn(name, types)

    def test_metrics_model_facade_delegates_to_raw_model(self):
        with self.app.app_context():
            summary = MetricsModel.summarize(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                region_id=self.region_id,
                incident_type_id=self.type_id,
            )
            details = MetricsModel.list_detailed(
                start=date(2026, 2, 1),
                end=date(2026, 2, 3),
                region_id=self.region_id,
                incident_type_id=self.type_id,
            )

        self.assertEqual(summary["count"], 5)
        self.assertEqual(len(details), 5)
        self.assertEqual(MetricsModel.format_duration(75), "01:15")
        self.assertEqual(MetricsModel.empty_summary("month")["group"], "month")
