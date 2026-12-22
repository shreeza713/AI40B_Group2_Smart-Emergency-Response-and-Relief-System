"""Backward-compatible helper functions for cached facilities (US 3.4).

The catalog and logic now live in app/models/cachedfacility.py.
These functions keep old imports working.
"""

from app.models.cachedfacility import (
    EARTH_RADIUS_METERS,
    FACILITIES,
    REGIONS,
    CachedFacilityModel,
    haversine_meters,
)

list_regions = CachedFacilityModel.list_regions
get_region = CachedFacilityModel.get_region
facilities_for_region = CachedFacilityModel.facilities_for_region
build_bundle = CachedFacilityModel.build_bundle
nearest_facilities = CachedFacilityModel.nearest_facilities

__all__ = [
    "EARTH_RADIUS_METERS",
    "FACILITIES",
    "REGIONS",
    "CachedFacilityModel",
    "list_regions",
    "get_region",
    "facilities_for_region",
    "build_bundle",
    "nearest_facilities",
    "haversine_meters",
]
