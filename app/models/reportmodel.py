import re
from datetime import datetime, timedelta
from uuid import uuid4

from app.models.basemodel import BaseModel
from app.models.database import Database
from app.models.mediamodel import ReportMedia
from app.models.severitymodel import SeverityClassifier
from app.models.sosmodel import DEFAULT_LOCATION, TYPE_LABELS


class Report(BaseModel):
    STOP_WORDS = {
        "a",
        "an",
        "the",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "at",
        "on",
        "in",
        "of",
        "to",
        "and",
        "for",
        "with",
        "my",
        "me",
        "i",
        "we",
        "there",
        "this",
        "that",
        "it",
        "has",
        "have",
        "had",
        "do",
        "does",
        "did",
        "from",
        "by",
        "as",
        "or",
        "but",
        "so",
        "if",
        "then",
        "than",
        "please",
        "help",
    }

    @property
    def table(self):
        return "reports"

    def __init__(self, emergency_type=None, description=None, media=None):
        self.id = None
        self.ref = None
        self.emergency_type = emergency_type
        self.description = description or ""
        self.place = DEFAULT_LOCATION["place"]
        self.lat = DEFAULT_LOCATION["lat"]
        self.lng = DEFAULT_LOCATION["lng"]
        self.created_at = None
        self.severity = "medium"
        self.confidence = 0
        self.duplicate_of = None
        self.is_duplicate = False
        self.override_severity = None
        self.override_by = None
        self.override_at = None
        self._media = media

    @property
    def type_label(self):
        return TYPE_LABELS.get(self.emergency_type, "Not sure")

    @property
    def time(self):
        if not self.created_at:
            return ""
        return self.created_at.strftime("%Y-%m-%d %H:%M:%S")

    @property
    def severity_label(self):
        return SeverityClassifier.LABELS.get(self.severity, "Medium")

    @property
    def effective_severity(self):
        if self.override_severity in SeverityClassifier.LEVELS:
            return self.override_severity
        if self.severity in SeverityClassifier.LEVELS:
            return self.severity
        return "medium"

    @property
    def effective_severity_label(self):
        return SeverityClassifier.LABELS.get(self.effective_severity, "Medium")

    @property
    def severity_rank(self):
        return SeverityClassifier.RANK[self.effective_severity]

    @property
    def is_overridden(self):
        return self.override_severity in SeverityClassifier.LEVELS

    @property
    def priority_key(self):
        created = self.created_at.timestamp() if self.created_at else 0
        return (-self.severity_rank, self.is_duplicate, -created)

    @property
    def media(self):
        if self._media is None:
            self._media = ReportMedia.for_report(self.id)
        return self._media

    @classmethod
    def from_row(cls, row):
        report = cls(row["emergency_type"], row["description"])
        report.id = row["id"]
        report.ref = row["ref"]
        report.place = row["place"]
        report.lat = float(row["lat"])
        report.lng = float(row["lng"])
        report.created_at = row["created_at"]
        report.severity = row.get("severity") or "medium"
        report.confidence = int(row.get("confidence") or 0)
        report.duplicate_of = row.get("duplicate_of")
        report.is_duplicate = bool(row.get("is_duplicate"))
        report.override_severity = row.get("override_severity")
        report.override_by = row.get("override_by")
        report.override_at = row.get("override_at")
        report._media = None
        return report

    def save(self):
        if self.emergency_type not in TYPE_LABELS:
            self.emergency_type = "not-sure"
        self.ref = uuid4().hex[:8].upper()
        self.created_at = datetime.now().replace(microsecond=0)
        self.severity, self.confidence = SeverityClassifier.classify(
            self.emergency_type, self.description
        )
        duplicate = self.find_duplicate()
        if duplicate:
            self.duplicate_of = duplicate["ref"]
            self.is_duplicate = True
        db = Database()
        self.id = db.execute(
            "INSERT INTO reports "
            "(ref, emergency_type, description, place, lat, lng, created_at, "
            "severity, confidence, duplicate_of, is_duplicate) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                self.ref,
                self.emergency_type,
                self.description,
                self.place,
                self.lat,
                self.lng,
                self.created_at,
                self.severity,
                self.confidence,
                self.duplicate_of,
                1 if self.is_duplicate else 0,
            ),
        )
        db.close()
        for item in self._media or []:
            media = ReportMedia(
                item["kind"],
                item["filename"],
                item["size"],
                item["compressed"],
            )
            media.save(self.id)
        return self

    def find_duplicate(self):
        cutoff = self.created_at - timedelta(minutes=60)
        db = Database()
        rows = db.fetch_all(
            "SELECT ref, description, created_at FROM reports "
            "WHERE emergency_type = %s AND place = %s AND is_duplicate = 0 "
            "AND created_at >= %s ORDER BY created_at DESC",
            (self.emergency_type, self.place, cutoff),
        )
        db.close()
        text = self.normalize(self.description)
        for row in rows:
            other = self.normalize(row["description"])
            if not text and not other:
                if (self.created_at - row["created_at"]).total_seconds() <= 600:
                    return row
            elif text and other:
                if text == other:
                    return row
                if len(text) >= 3 and len(other) >= 3:
                    if self.similarity(text, other) >= 0.5:
                        return row
        return None

    @classmethod
    def normalize(cls, text):
        clean = re.sub(r"[^a-z0-9\s]", " ", (text or "").lower())
        words = [
            word
            for word in clean.split()
            if len(word) > 1 and word not in cls.STOP_WORDS
        ]
        return set(words)

    @staticmethod
    def similarity(first, second):
        if not first or not second:
            return 0
        return len(first & second) / len(first | second)

    def set_override(self, severity, dispatcher):
        if severity not in SeverityClassifier.LEVELS:
            return False
        changed_at = datetime.now().replace(microsecond=0)
        db = Database()
        db.execute(
            "UPDATE reports SET override_severity = %s, override_by = %s, "
            "override_at = %s WHERE id = %s",
            (severity, dispatcher, changed_at, self.id),
        )
        db.close()
        self.override_severity = severity
        self.override_by = dispatcher
        self.override_at = changed_at
        return True

    def clear_override(self):
        db = Database()
        db.execute(
            "UPDATE reports SET override_severity = NULL, override_by = NULL, "
            "override_at = NULL WHERE id = %s",
            (self.id,),
        )
        db.close()
        self.override_severity = None
        self.override_by = None
        self.override_at = None

    @classmethod
    def find_by_ref(cls, ref):
        row = cls().find_by("ref", ref)
        return cls.from_row(row) if row else None

    @classmethod
    def all(cls):
        rows = cls().find_all("created_at DESC, id DESC")
        return [cls.from_row(row) for row in rows]

    @classmethod
    def priority_all(cls):
        reports = cls.all()
        reports.sort(key=lambda report: report.priority_key)
        return reports
