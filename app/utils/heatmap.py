"""Data and helpers for the Alerts / Risk Map page."""

from datetime import datetime


class Heatmap:
    """Disaster heatmap dataset and view builder."""

    DISASTER_TYPES = [
        ("all", "All"),
        ("flood", "Flood"),
        ("fire", "Fire"),
        ("earthquake", "Earthquake"),
        ("landslide", "Landslide"),
        ("weather", "Weather"),
    ]

    TIMELAPSE_FRAMES = [
        (0, "5 hours ago"),
        (1, "4 hours ago"),
        (2, "3 hours ago"),
        (3, "2 hours ago"),
        (4, "1 hour ago"),
        (5, "Live (Now)"),
    ]

    ZONES = [
        {
            "id": "thamel",
            "name": "Thamel",
            "district": "Kathmandu",
            "x_pct": 38,
            "y_pct": 42,
            "disaster_types": ["fire", "earthquake", "weather"],
            "severity": "critical",
            "timeline": ["advisory", "advisory", "warning", "warning", "critical", "critical"],
            "summary": "Active structural fire hazard and dense building congestion.",
            "advisory_note": "Avoid narrow alleys near Jyatha; emergency units on site.",
        },
        {
            "id": "baneshwor",
            "name": "Baneshwor",
            "district": "Kathmandu",
            "x_pct": 54,
            "y_pct": 56,
            "disaster_types": ["fire", "flood", "weather"],
            "severity": "critical",
            "timeline": ["safe", "advisory", "advisory", "warning", "critical", "critical"],
            "summary": "Commercial fire containment & Bagmati corridor waterlogging.",
            "advisory_note": "Use alternative routes away from New Baneshwor chowk.",
        },
        {
            "id": "koteshwor",
            "name": "Koteshwor",
            "district": "Kathmandu",
            "x_pct": 58,
            "y_pct": 70,
            "disaster_types": ["flood", "weather"],
            "severity": "warning",
            "timeline": ["safe", "safe", "advisory", "advisory", "warning", "warning"],
            "summary": "Underpass flooding and Manohara river bank overflow risk.",
            "advisory_note": "Low-lying roads submerged; avoid underpass transit.",
        },
        {
            "id": "gongabu",
            "name": "Gongabu / Ring Road",
            "district": "Kathmandu",
            "x_pct": 40,
            "y_pct": 24,
            "disaster_types": ["landslide", "weather"],
            "severity": "warning",
            "timeline": ["advisory", "advisory", "advisory", "warning", "warning", "warning"],
            "summary": "Slope saturation along northern foothills and arterial debris.",
            "advisory_note": "Monitor slope stability near Tokha road.",
        },
        {
            "id": "patan",
            "name": "Patan / Lalitpur",
            "district": "Lalitpur",
            "x_pct": 42,
            "y_pct": 74,
            "disaster_types": ["earthquake", "weather"],
            "severity": "advisory",
            "timeline": ["safe", "safe", "safe", "advisory", "advisory", "advisory"],
            "summary": "Minor aftershock monitoring in historic masonry zones.",
            "advisory_note": "Standard preparedness; heritage structures inspected.",
        },
        {
            "id": "bhaktapur",
            "name": "Bhaktapur",
            "district": "Bhaktapur",
            "x_pct": 82,
            "y_pct": 66,
            "disaster_types": ["landslide", "flood"],
            "severity": "advisory",
            "timeline": ["safe", "safe", "advisory", "advisory", "advisory", "advisory"],
            "summary": "Hanumante river level elevated; eastern hill road watch.",
            "advisory_note": "Stay clear of riverbanks during heavy downpours.",
        },
        {
            "id": "kirtipur",
            "name": "Kirtipur",
            "district": "Kathmandu",
            "x_pct": 22,
            "y_pct": 68,
            "disaster_types": ["earthquake", "landslide"],
            "severity": "safe",
            "timeline": ["safe", "safe", "safe", "safe", "safe", "safe"],
            "summary": "All sensors normal. No active warnings.",
            "advisory_note": "Normal operations across all wards.",
        },
        {
            "id": "budhanilkantha",
            "name": "Budhanilkantha",
            "district": "Kathmandu",
            "x_pct": 56,
            "y_pct": 14,
            "disaster_types": ["landslide", "weather"],
            "severity": "warning",
            "timeline": ["safe", "advisory", "advisory", "warning", "warning", "warning"],
            "summary": "Shivapuri foothill runoff and localized landslide alert.",
            "advisory_note": "Avoid steep trailheads and stream crossings.",
        },
    ]

    OFFICIAL_WARNINGS = [
        {
            "id": "WRN-2026-101",
            "title": "Flash Flood & River Basin Warning — Bagmati & Manohara",
            "zone_id": "koteshwor",
            "area": "Koteshwor & Baneshwor Corridor",
            "disaster_type": "flood",
            "severity": "critical",
            "source": "DHM Nepal",
            "verified": True,
            "issued_at": "12 min ago",
            "description": "Water levels at Gaurighat and Balkhu gauges approaching danger threshold due to sustained upstream rainfall.",
        },
        {
            "id": "WRN-2026-102",
            "title": "Urban Fire & High-Density Hazard Alert",
            "zone_id": "thamel",
            "area": "Thamel Ward 26",
            "disaster_type": "fire",
            "severity": "critical",
            "source": "NDRRMA",
            "verified": True,
            "issued_at": "18 min ago",
            "description": "Emergency fire suppression active. Residents within 500m advised to keep access lanes clear for fire tenders.",
        },
        {
            "id": "WRN-2026-103",
            "title": "Foothill Landslide & Slope Saturation Warning",
            "zone_id": "budhanilkantha",
            "area": "Budhanilkantha & Northern Ring Road",
            "disaster_type": "landslide",
            "severity": "warning",
            "source": "Dept. of Mines & Geology",
            "verified": True,
            "issued_at": "42 min ago",
            "description": "Cumulative 24-hour rainfall exceeds 95mm along Shivapuri slope. High risk of shallow debris slides.",
        },
        {
            "id": "WRN-2026-104",
            "title": "Severe Thunderstorm & Gusty Wind Advisory",
            "zone_id": "patan",
            "area": "Kathmandu Valley Basin",
            "disaster_type": "weather",
            "severity": "advisory",
            "source": "DHM Weather Forecasting",
            "verified": True,
            "issued_at": "1 hr ago",
            "description": "Lightning activity and wind gusts up to 55 km/h expected over the next 3 hours.",
        },
        {
            "id": "WRN-2026-105",
            "title": "Seismic Sensor Calibration & Minor Tremor Watch",
            "zone_id": "patan",
            "area": "Patan & Central Valley",
            "disaster_type": "earthquake",
            "severity": "advisory",
            "source": "National Earthquake Monitoring Center",
            "verified": True,
            "issued_at": "2 hrs ago",
            "description": "Routine monitoring following M2.8 micro-tremor 18km NW of Kathmandu. No structural damage reported.",
        },
    ]

    @classmethod
    def get_zone_by_id(cls, zone_id):
        for zone in cls.ZONES:
            if zone["id"] == zone_id:
                return zone
        return cls.ZONES[0]

    @classmethod
    def build_alerts_view(cls, disaster_type="all", frame=5, near_zone_id="thamel") -> dict:
        dtype = (disaster_type or "all").lower().strip()
        valid_types = {key for key, _ in cls.DISASTER_TYPES}
        if dtype not in valid_types:
            dtype = "all"

        try:
            frame_idx = int(frame)
        except (TypeError, ValueError):
            frame_idx = 5
        frame_idx = max(0, min(5, frame_idx))

        if dtype == "all":
            filtered_zones = cls.ZONES
            filtered_warnings = cls.OFFICIAL_WARNINGS
        else:
            filtered_zones = [z for z in cls.ZONES if dtype in z["disaster_types"]]
            filtered_warnings = [w for w in cls.OFFICIAL_WARNINGS if w["disaster_type"] == dtype]

        map_zones = []
        for z in filtered_zones:
            item = dict(z)
            item["active_severity"] = z["timeline"][frame_idx]
            map_zones.append(item)

        critical_count = sum(1 for z in map_zones if z["active_severity"] == "critical")
        at_risk_count = sum(
            1 for z in map_zones if z["active_severity"] in ("critical", "warning", "advisory")
        )

        near_zone = cls.get_zone_by_id(near_zone_id)
        near_zone_active_sev = near_zone["timeline"][frame_idx]
        near_warnings = [
            w for w in cls.OFFICIAL_WARNINGS
            if w["zone_id"] == near_zone["id"] or w["disaster_type"] in near_zone["disaster_types"]
        ][:3]

        next_frame = (frame_idx + 1) % 6
        frame_label = cls.TIMELAPSE_FRAMES[frame_idx][1]

        return {
            "disaster_types": cls.DISASTER_TYPES,
            "active_type": dtype,
            "frame": frame_idx,
            "frame_label": frame_label,
            "next_frame": next_frame,
            "timelapse_frames": cls.TIMELAPSE_FRAMES,
            "all_zones": cls.ZONES,
            "zones": map_zones,
            "warnings": filtered_warnings,
            "near_zone": near_zone,
            "near_zone_active_sev": near_zone_active_sev,
            "near_warnings": near_warnings,
            "stats": {
                "critical_zones": critical_count,
                "zones_at_risk": at_risk_count,
                "official_warnings": len(filtered_warnings),
            },
            "updated_at": datetime.now().strftime("%H:%M"),
        }


# Backwards-compatible module-level names.
DISASTER_TYPES = Heatmap.DISASTER_TYPES
TIMELAPSE_FRAMES = Heatmap.TIMELAPSE_FRAMES
ZONES = Heatmap.ZONES
OFFICIAL_WARNINGS = Heatmap.OFFICIAL_WARNINGS
get_zone_by_id = Heatmap.get_zone_by_id
build_alerts_view = Heatmap.build_alerts_view
