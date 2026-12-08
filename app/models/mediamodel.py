from app.models.basemodel import BaseModel
from app.models.database import Database


class ReportMedia(BaseModel):
    @property
    def table(self):
        return "report_media"

    def __init__(self, kind=None, filename=None, size=None, compressed=False):
        self.id = None
        self.report_id = None
        self.kind = kind
        self.filename = filename
        self.size = size
        self.compressed = compressed

    @classmethod
    def from_row(cls, row):
        media = cls(
            row["kind"],
            row["filename"],
            row["size_label"],
            bool(row["compressed"]),
        )
        media.id = row["id"]
        media.report_id = row["report_id"]
        return media

    @classmethod
    def for_report(cls, report_id):
        db = Database()
        rows = db.fetch_all(
            "SELECT * FROM report_media WHERE report_id = %s ORDER BY id",
            (report_id,),
        )
        db.close()
        return [cls.from_row(row) for row in rows]

    def save(self, report_id):
        db = Database()
        self.id = db.execute(
            "INSERT INTO report_media (report_id, kind, filename, size_label, compressed) VALUES (%s, %s, %s, %s, %s)",
            (
                report_id,
                self.kind,
                self.filename,
                self.size,
                1 if self.compressed else 0,
            ),
        )
        db.close()
        self.report_id = report_id
        return self
