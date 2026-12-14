"""Report persistence using a JSON file (no ORM)."""

import json
import os

from flask import current_app


class ReportModel:
    """Store and read emergency / hazard reports from data/reports.json."""

    DATA_FOLDER = "data"
    DATA_FILE = "reports.json"

    @classmethod
    def file_path(cls) -> str:
        folder = os.path.join(current_app.root_path, cls.DATA_FOLDER)
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, cls.DATA_FILE)

    @classmethod
    def load(cls) -> list:
        """Read every stored report, or an empty list when none exist."""
        path = cls.file_path()
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as file:
                reports = json.load(file)
            return reports if isinstance(reports, list) else []
        except (json.JSONDecodeError, OSError):
            current_app.logger.exception("Could not read reports.json")
            return []

    @classmethod
    def save(cls, reports: list) -> None:
        """Write the full report list back to disk."""
        with open(cls.file_path(), "w", encoding="utf-8") as file:
            json.dump(reports, file, indent=4)

    @classmethod
    def add(cls, report: dict) -> dict:
        """Append one report and persist it."""
        reports = cls.load()
        reports.append(report)
        cls.save(reports)
        return report

    @classmethod
    def find_by_type(cls, report_type: str) -> list:
        """Return stored reports of the given type."""
        return [
            report for report in cls.load()
            if report.get("report_type") == report_type
        ]

    @classmethod
    def hazard_reports(cls) -> list:
        """Return only hazard reports."""
        return cls.find_by_type("hazard")
