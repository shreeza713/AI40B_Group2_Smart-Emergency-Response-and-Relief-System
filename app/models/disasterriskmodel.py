"""Predictive disaster risk scores (User Story 8.5, Relief Planner).

The score for each region has two parts:

* Historical incidents saved in emergency reports (up to 60 points).
* Live weather from Open-Meteo (up to 40 points).

The total is capped at 100 and mapped to a High, Medium or Low level.
"""

import json
import time
import urllib.request
from datetime import datetime

from app.models.emergency_report import EmergencyReport


class DisasterRiskModel:
    """Build regional disaster risk scores from incident history and weather."""

    # Regions shown on the regional map (User Story 8.5).
    REGIONS = (
        {
            "key": "kathmandu",
            "name": "Kathmandu Valley",
            "lat": 27.7172,
            "lng": 85.3240,
            "keywords": ("kathmandu",),
        },
        {
            "key": "pokhara",
            "name": "Pokhara",
            "lat": 28.2096,
            "lng": 83.9856,
            "keywords": ("pokhara", "kaski"),
        },
        {
            "key": "chitwan",
            "name": "Chitwan",
            "lat": 27.5291,
            "lng": 84.3542,
            "keywords": ("chitwan", "bharatpur"),
        },
        {
            "key": "birgunj",
            "name": "Birgunj",
            "lat": 27.0104,
            "lng": 84.8770,
            "keywords": ("birgunj", "parsa"),
        },
        {
            "key": "biratnagar",
            "name": "Biratnagar",
            "lat": 26.4525,
            "lng": 87.2718,
            "keywords": ("biratnagar", "morang"),
        },
        {
            "key": "nepalgunj",
            "name": "Nepalgunj",
            "lat": 28.0500,
            "lng": 81.6167,
            "keywords": ("nepalgunj", "banke"),
        },
    )

    SEVERITY_WEIGHT = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}

    ACTIONS = {
        "High": "Pre-position rescue teams, medical kits and water in this region now.",
        "Medium": "Stage supplies at the nearest depot and monitor updates.",
        "Low": "Keep normal stock. Review again on the next update.",
    }

    RESOURCES = {
        "High": ["Rescue team", "Medical kits", "Drinking water", "Temporary shelter"],
        "Medium": ["Drinking water", "Food packs", "First aid kits"],
        "Low": ["Routine stock check"],
    }

    WEATHER_TTL_SECONDS = 600
    HISTORICAL_MAX = 60.0
    WEATHER_MAX = 40.0

    # Cached live weather: {"at": timestamp, "data": {region_key: {...}}}
    _weather_cache = {"at": 0.0, "data": {}}

    # ---------------------------------------------------------------- scoring

    @classmethod
    def score_regions(cls, reports=None):
        """Return (region score list, weather_is_live).

        The list is sorted by score, highest first.  When ``reports`` is not
        given, saved emergency reports are loaded from the database.
        """
        if reports is None:
            try:
                reports = EmergencyReport.admin_list(status="all") or []
            except Exception:
                reports = []

        weather, weather_is_live = cls.weather_snapshot()
        regions = []

        for region in cls.REGIONS:
            incidents = 0
            incident_weight = 0
            for report in reports:
                location = (report.get("location") or "").lower()
                if not any(word in location for word in region["keywords"]):
                    continue
                incidents += 1
                severity = (
                    report.get("effective_severity")
                    or report.get("severity")
                    or "Low"
                )
                incident_weight += cls.SEVERITY_WEIGHT.get(severity, 1)

            historical_score = min(cls.HISTORICAL_MAX, incident_weight * 6.0)

            weather_data = weather.get(region["key"]) or {}
            rain = float(weather_data.get("rain") or 0)
            wind = float(weather_data.get("wind") or 0)
            weather_score = min(
                cls.WEATHER_MAX, rain * 4.0 + wind * 0.45
            )

            score = int(round(min(100.0, historical_score + weather_score)))
            level = cls.risk_level(score)
            point = cls.map_point(region["lat"], region["lng"])

            regions.append(
                {
                    "key": region["key"],
                    "name": region["name"],
                    "score": score,
                    "level": level,
                    "incidents": incidents,
                    "historical_score": int(round(historical_score)),
                    "weather_score": int(round(weather_score)),
                    "rain": round(rain, 1),
                    "wind": round(wind, 1),
                    "weather_label": (
                        cls.weather_label(rain, wind)
                        if weather_data
                        else "Weather unavailable"
                    ),
                    "action": cls.ACTIONS[level],
                    "resources": list(cls.RESOURCES[level]),
                    "x": point["x"],
                    "y": point["y"],
                }
            )

        regions.sort(key=lambda item: -item["score"])
        return regions, weather_is_live

    @staticmethod
    def risk_level(score):
        """Map a 0-100 score to a risk level."""
        if score >= 70:
            return "High"
        if score >= 45:
            return "Medium"
        return "Low"

    @classmethod
    def summarize(cls, regions):
        """Return page summary values for the scored regions."""
        average_score = (
            int(round(sum(item["score"] for item in regions) / len(regions)))
            if regions
            else 0
        )
        return {
            "average_score": average_score,
            "top_region": regions[0] if regions else None,
            "high_regions": [
                item for item in regions if item["level"] == "High"
            ],
            "medium_regions": [
                item for item in regions if item["level"] == "Medium"
            ],
        }

    @staticmethod
    def map_point(lat, lng):
        """Project a Nepal coordinate into the page map area (400 x 240)."""
        x = 24 + ((lng - 80.0) / 8.5) * 352
        y = 216 - ((lat - 26.0) / 3.0) * 192
        return {"x": round(x, 1), "y": round(y, 1)}

    @staticmethod
    def weather_label(rain, wind):
        """Return a short, human readable weather label."""
        if rain >= 7.5:
            return "Heavy rain"
        if rain >= 2.5:
            return "Moderate rain"
        if rain > 0.2:
            return "Light rain"
        if wind >= 40:
            return "Strong wind"
        if wind >= 25:
            return "Breezy"
        return "Calm and dry"

    # ---------------------------------------------------------------- weather

    @classmethod
    def weather_snapshot(cls, regions=None):
        """Fetch current rain and wind from Open-Meteo.

        Returns (data_by_region_key, is_live).  When the live feed fails, the
        result is ({}, False) and scores use incident history only.
        """
        regions = regions or cls.REGIONS
        now = time.time()
        cache = cls._weather_cache
        if cache["data"] and now - cache["at"] < cls.WEATHER_TTL_SECONDS:
            return cache["data"], True

        lats = ",".join(str(region["lat"]) for region in regions)
        lngs = ",".join(str(region["lng"]) for region in regions)
        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lats}&longitude={lngs}"
            "&current=precipitation,wind_speed_10m,weather_code"
            "&timezone=auto"
        )
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "ResponZa/1.0"}
            )
            with urllib.request.urlopen(request, timeout=2.5) as response:
                payload = json.loads(response.read().decode("utf-8"))
            items = payload if isinstance(payload, list) else [payload]
            weather = {}
            for region, item in zip(regions, items):
                current = (item or {}).get("current") or {}
                weather[region["key"]] = {
                    "rain": float(current.get("precipitation") or 0),
                    "wind": float(current.get("wind_speed_10m") or 0),
                    "code": current.get("weather_code"),
                }
            if not weather:
                raise ValueError("empty weather payload")
            cache["at"] = now
            cache["data"] = weather
            return weather, True
        except Exception:
            return {}, False

    # ------------------------------------------------------------------- api

    @classmethod
    def latest_update_label(cls):
        """Return the timestamp label shown on the risk page."""
        return datetime.now().strftime("%Y-%m-%d %H:%M")
