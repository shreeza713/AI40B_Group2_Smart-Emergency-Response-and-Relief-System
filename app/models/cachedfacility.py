"""Cached hospital and shelter model for offline map downloads (US 3.4).

Plain Python catalog. No database table is used for this feature.
Facility positions and addresses are approximate and must be checked
with local authorities during an emergency.
"""

from datetime import datetime, timezone
import math

EARTH_RADIUS_METERS = 6371000.0

REGIONS = (
    {
        "id": "kathmandu-valley",
        "name": "Kathmandu Valley",
        "center": {"lat": 27.7172, "lng": 85.3240},
        "bounds": {
            "south": 27.62,
            "north": 27.80,
            "west": 85.20,
            "east": 85.46,
        },
        "min_zoom": 11,
        "max_zoom": 14,
    },
    {
        "id": "kathmandu",
        "name": "Kathmandu",
        "center": {"lat": 27.7172, "lng": 85.3240},
        "bounds": {
            "south": 27.68,
            "north": 27.76,
            "west": 85.28,
            "east": 85.38,
        },
        "min_zoom": 12,
        "max_zoom": 15,
    },
    {
        "id": "lalitpur",
        "name": "Lalitpur",
        "center": {"lat": 27.6678, "lng": 85.3192},
        "bounds": {
            "south": 27.63,
            "north": 27.70,
            "west": 85.28,
            "east": 85.36,
        },
        "min_zoom": 12,
        "max_zoom": 15,
    },
    {
        "id": "bhaktapur",
        "name": "Bhaktapur",
        "center": {"lat": 27.6722, "lng": 85.4281},
        "bounds": {
            "south": 27.64,
            "north": 27.71,
            "west": 85.39,
            "east": 85.47,
        },
        "min_zoom": 12,
        "max_zoom": 15,
    },
)

FACILITIES = (
    {
        "id": "hospital-tuth",
        "name": "Tribhuvan University Teaching Hospital",
        "category": "hospital",
        "address": "Maharajgunj, Kathmandu",
        "lat": 27.7362,
        "lng": 85.3310,
    },
    {
        "id": "hospital-bir",
        "name": "Bir Hospital",
        "category": "hospital",
        "address": "Kanti Path, Kathmandu",
        "lat": 27.7075,
        "lng": 85.3175,
    },
    {
        "id": "hospital-patan",
        "name": "Patan Hospital",
        "category": "hospital",
        "address": "Lagankhel, Lalitpur",
        "lat": 27.6678,
        "lng": 85.3192,
    },
    {
        "id": "hospital-kmcth",
        "name": "Kathmandu Medical College Teaching Hospital",
        "category": "hospital",
        "address": "Sinamangal, Kathmandu",
        "lat": 27.6939,
        "lng": 85.3490,
    },
    {
        "id": "hospital-nmcth",
        "name": "Nepal Medical College Teaching Hospital",
        "category": "hospital",
        "address": "Attarkhel, Kathmandu",
        "lat": 27.7386,
        "lng": 85.3658,
    },
    {
        "id": "hospital-bhaktapur-cancer",
        "name": "Bhaktapur Cancer Hospital",
        "category": "hospital",
        "address": "Dudhpati, Bhaktapur",
        "lat": 27.6778,
        "lng": 85.4310,
    },
    {
        "id": "shelter-tundikhel",
        "name": "Tundikhel Open Ground Shelter",
        "category": "shelter",
        "address": "Tundikhel, Kathmandu",
        "lat": 27.7040,
        "lng": 85.3160,
    },
    {
        "id": "shelter-maitighar",
        "name": "Maitighar Open Space Shelter",
        "category": "shelter",
        "address": "Maitighar, Kathmandu",
        "lat": 27.6926,
        "lng": 85.3238,
    },
    {
        "id": "shelter-patan",
        "name": "Patan Durbar Square Shelter",
        "category": "shelter",
        "address": "Patan, Lalitpur",
        "lat": 27.6727,
        "lng": 85.3250,
    },
    {
        "id": "shelter-bhaktapur",
        "name": "Bhaktapur Durbar Square Shelter",
        "category": "shelter",
        "address": "Bhaktapur",
        "lat": 27.6722,
        "lng": 85.4281,
    },
    {
        "id": "shelter-swayambhu",
        "name": "Swayambhu Open Shelter",
        "category": "shelter",
        "address": "Swayambhu, Kathmandu",
        "lat": 27.7149,
        "lng": 85.2900,
    },
    {
        "id": "shelter-kirtipur",
        "name": "Kirtipur Community Shelter",
        "category": "shelter",
        "address": "Kirtipur, Kathmandu",
        "lat": 27.6790,
        "lng": 85.2790,
    },
)


def haversine_meters(lat1, lng1, lat2, lng2):
    """Great-circle distance in meters between two GPS points."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return EARTH_RADIUS_METERS * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _inside_bounds(lat, lng, bounds):
    return (
        bounds["south"] <= lat <= bounds["north"]
        and bounds["west"] <= lng <= bounds["east"]
    )


class CachedFacilityModel:
    """Read-only catalog of hospitals and shelters for offline map use."""

    @staticmethod
    def list_regions():
        """Return all regions that can be downloaded for offline use."""
        return [dict(region) for region in REGIONS]

    @staticmethod
    def get_region(region_id):
        """Return one region by id, or None."""
        for region in REGIONS:
            if region["id"] == region_id:
                return dict(region)
        return None

    @staticmethod
    def facilities_for_region(region_id):
        """Return cached hospitals and shelters inside a region's bounds."""
        region = CachedFacilityModel.get_region(region_id)
        if region is None:
            return []
        bounds = region["bounds"]
        items = [
            dict(facility)
            for facility in FACILITIES
            if _inside_bounds(facility["lat"], facility["lng"], bounds)
        ]
        items.sort(key=lambda item: (item["category"], item["name"]))
        return items

    @staticmethod
    def build_bundle(region_id):
        """Build the offline package for one region, or None if unknown."""
        region = CachedFacilityModel.get_region(region_id)
        if region is None:
            return None
        facilities = CachedFacilityModel.facilities_for_region(region_id)
        return {
            "region": region,
            "facilities": facilities,
            "facility_count": len(facilities),
            "source": "ResponZa cached facility catalog",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def nearest_facilities(lat, lng, region_id=None, limit=5):
        """Return nearest facilities with straight-line distance in meters."""
        candidates = (
            CachedFacilityModel.facilities_for_region(region_id)
            if region_id
            else list(FACILITIES)
        )
        ranked = []
        for facility in candidates:
            item = dict(facility)
            item["distance_meters"] = round(
                haversine_meters(lat, lng, facility["lat"], facility["lng"])
            )
            ranked.append(item)
        ranked.sort(key=lambda item: item["distance_meters"])
        return ranked[: max(0, int(limit))]
