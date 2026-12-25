from collections import defaultdict
from datetime import date, datetime, timedelta

from app.models.base_model import BaseModel


class MetricsModel(BaseModel):
    # Assumed table and columns: change to match yours.
    TABLE = "emergency_reports"

    def options(self, column):
        if column not in ("region", "incident_type"):
            raise ValueError("Unknown column")
        sql = f"SELECT DISTINCT {column} FROM {self.TABLE} WHERE {column} IS NOT NULL ORDER BY 1"
        return [row[0] for row in self.query(sql)]

    def fetch(self, start, end, region=None, incident_type=None):
        sql = f"""SELECT id, region, incident_type, received_at, arrived_at
                  FROM {self.TABLE}
                  WHERE arrived_at IS NOT NULL
                    AND received_at >= ? AND received_at < ?"""
        params = [start.isoformat(), (end + timedelta(days=1)).isoformat()]
        if region:
            sql += " AND region = ?"
            params.append(region)
        if incident_type:
            sql += " AND incident_type = ?"
            params.append(incident_type)
        rows = []
        for id_, reg, kind, received, arrived in self.query(sql + " ORDER BY received_at", params):
            gap = datetime.fromisoformat(arrived) - datetime.fromisoformat(received)
            rows.append({"id": id_, "region": reg, "incident_type": kind,
                         "received_at": received, "arrived_at": arrived,
                         "response_seconds": round(gap.total_seconds())})
        return rows

    @staticmethod
    def summarise(rows, group="day"):
        buckets = defaultdict(list)
        for row in rows:
            day = date.fromisoformat(row["received_at"][:10])
            if group == "week":
                day -= timedelta(days=day.weekday())
            elif group == "month":
                day = day.replace(day=1)
            buckets[day].append(row["response_seconds"])
        total = sum(r["response_seconds"] for r in rows)
        return {
            "count": len(rows),
            "average_seconds": round(total / len(rows)) if rows else None,
            "trend": [{"period": d.isoformat(), "seconds": round(sum(v) / len(v))}
                      for d, v in sorted(buckets.items())],
        }