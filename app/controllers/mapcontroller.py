"""Live Map page controllers (/map)."""

import json
import math
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import current_app, jsonify, render_template, request
from flask.views import MethodView

from app.utils.auth_guards import login_required


OVERPASS_URLS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_TIMEOUT_SECONDS = 20
NOMINATIM_TIMEOUT_SECONDS = 12
SEARCH_RADIUS_METERS = 10000
SERVICE_LABELS = {
    "hospital": "Hospital",
    "shelter": "Shelter",
    "police": "Police station",
    "fire_station": "Fire station",
}


class MapView(MethodView):
    """Render the live map page."""

    decorators = [login_required]

    def get(self):
        return render_template("map.html", active_nav="map")


class NearbyServicesUnavailable(Exception):
    """Raised when the OpenStreetMap service cannot provide search results."""


def _distance_meters(origin_lat, origin_lng, place_lat, place_lng):
    radians = math.radians
    latitude_delta = radians(place_lat - origin_lat)
    longitude_delta = radians(place_lng - origin_lng)
    value = min(
        1,
        math.sin(latitude_delta / 2) ** 2
        + math.cos(radians(origin_lat))
        * math.cos(radians(place_lat))
        * math.sin(longitude_delta / 2) ** 2,
    )
    return 6371000 * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def _category_for(tags):
    amenity = tags.get("amenity")
    if amenity in ("hospital", "clinic"):
        return "hospital"
    if amenity == "police":
        return "police"
    if amenity == "fire_station":
        return "fire_station"
    if (
        amenity == "shelter"
        or tags.get("social_facility") == "shelter"
        or tags.get("emergency") == "shelter"
    ):
        return "shelter"
    return None


def _location_text(value):
    return value.strip() if isinstance(value, str) else ""


def _fetch_overpass_elements(latitude, longitude):
    query = f"""
        [out:json][timeout:18];
        (
          nwr["amenity"~"^(hospital|clinic|shelter|police|fire_station)$"]
            (around:{SEARCH_RADIUS_METERS},{latitude},{longitude});
          nwr["social_facility"="shelter"]
            (around:{SEARCH_RADIUS_METERS},{latitude},{longitude});
          nwr["emergency"="shelter"]
            (around:{SEARCH_RADIUS_METERS},{latitude},{longitude});
        );
        out center tags;
    """
    for endpoint in OVERPASS_URLS:
        upstream_request = Request(
            endpoint,
            data=urlencode({"data": query}).encode("utf-8"),
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
                "User-Agent": "ResponZa/1.0",
            },
            method="POST",
        )
        try:
            with urlopen(upstream_request, timeout=OVERPASS_TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            current_app.logger.warning(
                "OpenStreetMap nearby search returned HTTP %s from %s.",
                error.code,
                endpoint,
            )
            continue
        except (
            URLError,
            TimeoutError,
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as error:
            current_app.logger.warning(
                "OpenStreetMap nearby search failed at %s (%s).",
                endpoint,
                type(error).__name__,
            )
            continue

        if (
            not isinstance(payload, dict)
            or payload.get("remark")
            or not isinstance(payload.get("elements"), list)
        ):
            current_app.logger.warning(
                "OpenStreetMap returned an invalid nearby-search response from %s.",
                endpoint,
            )
            continue

        return payload["elements"]

    raise NearbyServicesUnavailable


def _fetch_nominatim_elements(latitude, longitude):
    latitude_delta = 0.09
    longitude_delta = 0.11
    viewbox = (
        f"{longitude - longitude_delta},{latitude + latitude_delta},"
        f"{longitude + longitude_delta},{latitude - latitude_delta}"
    )
    queries = {
        "hospital": "hospital",
        "shelter": "emergency shelter",
        "police": "police station",
        "fire_station": "fire station",
    }
    elements = []

    for category, query in queries.items():
        params = urlencode({
            "q": query,
            "format": "json",
            "addressdetails": "1",
            "limit": "5",
            "bounded": "1",
            "viewbox": viewbox,
        })
        upstream_request = Request(
            f"{NOMINATIM_URL}?{params}",
            headers={
                "User-Agent": "ResponZa/1.0",
                "Accept": "application/json",
            },
        )
        try:
            with urlopen(
                upstream_request,
                timeout=NOMINATIM_TIMEOUT_SECONDS,
            ) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (
            HTTPError,
            URLError,
            TimeoutError,
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as error:
            current_app.logger.warning(
                "OpenStreetMap Nominatim fallback failed for %s (%s).",
                category,
                type(error).__name__,
            )
            continue

        if not isinstance(payload, list):
            continue
        for place in payload:
            if not isinstance(place, dict):
                continue
            try:
                place_lat = float(place["lat"])
                place_lng = float(place["lon"])
            except (KeyError, TypeError, ValueError):
                continue

            address = place.get("display_name")
            name = place.get("name") or place.get("display_name") or SERVICE_LABELS[category]
            tags = {"amenity": category, "name": name}
            if isinstance(address, str) and address:
                tags["addr:street"] = address
            elements.append({
                "lat": place_lat,
                "lon": place_lng,
                "tags": tags,
            })

    if not elements:
        raise NearbyServicesUnavailable
    return elements


def _find_nearest_services(latitude, longitude, elements):
    services = {category: None for category in SERVICE_LABELS}
    nearest_distances = {}

    for element in elements:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags")
        if not isinstance(tags, dict):
            continue

        category = _category_for(tags)
        if category is None:
            continue

        point = element.get("center", element)
        if not isinstance(point, dict):
            continue
        try:
            place_lat = float(point["lat"])
            place_lng = float(point["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not math.isfinite(place_lat) or not math.isfinite(place_lng):
            continue
        if not -90 <= place_lat <= 90 or not -180 <= place_lng <= 180:
            continue

        distance = _distance_meters(latitude, longitude, place_lat, place_lng)
        if distance > SEARCH_RADIUS_METERS:
            continue
        if distance >= nearest_distances.get(category, float("inf")):
            continue

        street = " ".join(
            part for part in (
                _location_text(tags.get("addr:housenumber")),
                _location_text(tags.get("addr:street")),
            ) if part
        )
        address = ", ".join(
            part for part in (street, _location_text(tags.get("addr:city"))) if part
        )
        services[category] = {
            "name": (
                _location_text(tags.get("name"))
                or _location_text(tags.get("name:en"))
                or SERVICE_LABELS[category]
            ),
            "lat": place_lat,
            "lng": place_lng,
            "distance_meters": round(distance),
            "address": address,
        }
        nearest_distances[category] = distance

    return services


class NearbyServicesView(MethodView):
    """Find the nearest emergency services around supplied coordinates."""

    def post(self):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Send a JSON object with latitude and longitude."), 400

        raw_latitude = data.get("lat")
        raw_longitude = data.get("lng")
        if isinstance(raw_latitude, bool) or isinstance(raw_longitude, bool):
            return jsonify(error="Latitude and longitude must be numbers."), 400
        try:
            latitude = float(raw_latitude)
            longitude = float(raw_longitude)
        except (TypeError, ValueError):
            return jsonify(error="Latitude and longitude must be numbers."), 400

        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            return jsonify(error="Latitude or longitude is out of range."), 400

        try:
            elements = _fetch_overpass_elements(latitude, longitude)
        except NearbyServicesUnavailable:
            try:
                elements = _fetch_nominatim_elements(latitude, longitude)
            except NearbyServicesUnavailable:
                return jsonify(
                    error="Nearby services are temporarily unavailable. Please try again."
                ), 502

        return jsonify(
            services=_find_nearest_services(latitude, longitude, elements),
            result_count=len(elements),
        )
