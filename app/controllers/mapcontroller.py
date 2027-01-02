"""Unified Map page controllers (/map): incidents, safe routes, nearby services."""

from datetime import datetime
import json
import math
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import (
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask.views import MethodView

from app.models.emergency_report import EmergencyReport
from app.models.navigationmodel import RouteModel
from app.models.notificationmodel import NotificationModel
from app.models.reportmodel import ReportModel
from app.utils.auth_guards import login_required
from app.utils.incidents_data import IncidentsData
from app.utils.navigation import Pathfinder

OVERPASS_URLS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_TIMEOUT_SECONDS = 20
NOMINATIM_TIMEOUT_SECONDS = 12
SEARCH_RADIUS_METERS = 5000
SERVICE_LABELS = {
    "hospital": "Hospital",
    "clinic": "Clinic",
    "shelter": "Shelter",
    "police": "Police station",
    "fire_station": "Fire station",
}
MAX_NEARBY_OPTIONS = 5

def _build_live_map_payload(selected_type, selected_status, selected_region):
    try:
        return EmergencyReport.list_for_live_map(
            emergency_type=selected_type,
            status=selected_status,
            region=selected_region,
        ), False
    except Exception:
        current_app.logger.exception("Failed to load live map incidents from MySQL")
        return {
            "incidents": [],
            "unmapped_incidents": [],
            "mapped_count": 0,
            "unmapped_count": 0,
            "total_matching": 0,
        }, True


def build_map_page_context():
    """Build every dataset used by the unified Map page."""
    selected_type = request.args.get("type", "all").strip() or "all"
    selected_status = request.args.get("status", "active").strip() or "active"
    selected_region = request.args.get("region", "").strip()
    refreshed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    map_data, map_error = _build_live_map_payload(
        selected_type, selected_status, selected_region
    )

    # --- Blocked-road safe route navigation ---
    route_model = RouteModel()
    nodes = route_model.fetch_all_nodes()
    segments = route_model.fetch_all_segments()
    node_ids = [node["node_id"] for node in nodes]

    start_id = request.args.get("start", default=1, type=int)
    end_id = request.args.get("end", default=6, type=int)
    travel_mode = request.args.get("mode", default="vehicle", type=str)
    if travel_mode not in ("walking", "vehicle"):
        travel_mode = "vehicle"
    if start_id not in node_ids:
        start_id = node_ids[0] if node_ids else 1
    if end_id not in node_ids:
        end_id = node_ids[-1] if node_ids else 6

    route_result = Pathfinder().calculate_safe_route(
        nodes, segments, start_id, end_id, travel_mode
    )
    blocked_segments = [seg for seg in segments if seg.get("is_blocked")]
    start_node = next((n for n in nodes if n["node_id"] == start_id), None)
    end_node = next((n for n in nodes if n["node_id"] == end_id), None)

    navigation = {
        "nodes": nodes,
        "segments": segments,
        "blocked_segments": blocked_segments,
        "start_node": start_node,
        "end_node": end_node,
        "start_id": start_id,
        "end_id": end_id,
        "mode": travel_mode,
        "route": {
            "found": route_result["found"],
            "total_distance_km": route_result["total_distance_km"],
            "eta_minutes": route_result["eta_minutes"],
            "mode": route_result["mode"],
            "path": [
                [node["lat"], node["lng"]] for node in route_result["nodes"]
            ],
            "road_names": [
                seg["road_name"] for seg in route_result["segments"]
            ],
        },
    }

    # --- Nearby services panel, incident queue, and community hazards ---
    incidents = IncidentsData.get_incidents()
    hazards = ReportModel.hazard_reports()
    pending_hazards = [
        hazard for hazard in hazards
        if hazard.get("status") == "Pending Verification"
    ]

    page_data = {
        "live": map_data,
        "navigation": navigation,
        "filters": {
            "type": selected_type,
            "status": selected_status,
            "region": selected_region,
        },
    }

    return {
        "active_nav": "map",
        "map_data": map_data,
        "map_error": map_error,
        "refreshed_at": refreshed_at,
        "emergency_types": EmergencyReport.EMERGENCY_TYPES,
        "status_choices": EmergencyReport.STATUS_CHOICES,
        "selected_type": selected_type,
        "selected_status": selected_status,
        "selected_region": selected_region,
        "navigation": navigation,
        "blocked_segments": blocked_segments,
        "start_id": start_id,
        "end_id": end_id,
        "travel_mode": travel_mode,
        "incidents": incidents,
        "hazards": hazards,
        "pending_hazards": pending_hazards,
        "page_data": page_data,
    }


class MapView(MethodView):
    """Render the unified Map page with live incidents, safe routes, and nearby services."""

    decorators = [login_required]

    def get(self):
        return render_template("map.html", **build_map_page_context())


class MapIncidentsFeedView(MethodView):
    """JSON feed for the live incident map on the unified Map page."""

    decorators = [login_required]

    def get(self):
        selected_type = request.args.get("type", "all").strip()
        selected_status = request.args.get("status", "active").strip()
        selected_region = request.args.get("region", "").strip()
        data, error = _build_live_map_payload(
            selected_type, selected_status, selected_region
        )
        if error:
            return jsonify(error="Unable to load live incidents from MySQL."), 503
        data["refreshed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return jsonify(data), 200


class ReportHazardView(MethodView):
    """Mark a road segment as blocked from the Map page."""

    decorators = [login_required]

    def post(self):
        segment_id = request.form.get("segment_id", type=int)
        hazard_title = request.form.get("hazard_title", default="Blocked Road")
        location_name = request.form.get("location_name", default="Kathmandu Valley")
        start_id = request.form.get("start", default=1, type=int)
        end_id = request.form.get("end", default=6, type=int)
        mode = request.form.get("mode", default="vehicle", type=str)

        if segment_id:
            RouteModel().report_road_hazard(segment_id, hazard_title, location_name)
            try:
                NotificationModel.create_notification(
                    user_id=session.get("user_id"),
                    title="Road hazard reported",
                    message=f"{hazard_title} reported at {location_name}.",
                    area=location_name,
                    severity="warning",
                    link=url_for("map.index"),
                )
            except Exception:
                current_app.logger.exception("Failed to send hazard notification")
            flash("Blocked road reported. Safe routes now avoid that road.", "success")
        else:
            flash("Choose a road to block.", "error")

        return redirect(
            url_for("map.index", start=start_id, end=end_id, mode=mode) + "#safe-route"
        )


class ResetHazardsView(MethodView):
    """Clear every blocked road and restore normal routing."""

    decorators = [login_required]

    def post(self):
        start_id = request.form.get("start", default=1, type=int)
        end_id = request.form.get("end", default=6, type=int)
        mode = request.form.get("mode", default="vehicle", type=str)

        RouteModel().reset_all_hazards()
        flash("All blocked roads were cleared.", "success")
        return redirect(
            url_for("map.index", start=start_id, end=end_id, mode=mode) + "#safe-route"
        )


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
    healthcare = tags.get("healthcare")
    if amenity == "hospital" or healthcare == "hospital":
        return "hospital"
    if amenity == "clinic" or healthcare == "clinic":
        return "clinic"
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


def _is_explicitly_closed(tags):
    closed_values = {
        "closed",
        "permanently closed",
        "temporarily closed",
        "inactive",
        "not operational",
        "disused",
        "abandoned",
        "demolished",
    }
    for key in ("operational_status", "operational:status", "status"):
        value = _location_text(tags.get(key)).casefold().replace("_", " ")
        if value in closed_values:
            return True

    truthy_values = {"yes", "true", "1"}
    for key in ("disused", "abandoned", "demolished", "closed"):
        if _location_text(tags.get(key)).casefold() in truthy_values:
            return True

    falsey_values = {"", "no", "false", "0"}
    for key in ("disused:amenity", "abandoned:amenity", "demolished:amenity"):
        value = _location_text(tags.get(key)).casefold()
        if value not in falsey_values:
            return True

    opening_hours = " ".join(
        _location_text(tags.get("opening_hours")).casefold().split()
    )
    return opening_hours in {
        "closed",
        "off",
        "no",
        "0",
        "mo-su off",
        "mo-su closed",
    }


def _fetch_overpass_elements(latitude, longitude):
    query = f"""
        [out:json][timeout:18];
        (
          nwr["amenity"~"^(hospital|clinic|shelter|police|fire_station)$"]
            (around:{SEARCH_RADIUS_METERS},{latitude},{longitude});
          nwr["healthcare"~"^(hospital|clinic)$"]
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
    latitude_delta = SEARCH_RADIUS_METERS / 111_320
    longitude_delta = min(
        180,
        latitude_delta / max(abs(math.cos(math.radians(latitude))), 0.01),
    )
    viewbox = (
        f"{max(-180, longitude - longitude_delta)},"
        f"{min(90, latitude + latitude_delta)},"
        f"{min(180, longitude + longitude_delta)},"
        f"{max(-90, latitude - latitude_delta)}"
    )
    queries = {
        "hospital": "hospital",
        "clinic": "clinic",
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
    services = {category: [] for category in SERVICE_LABELS}

    for element in elements:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags")
        if not isinstance(tags, dict):
            continue

        category = _category_for(tags)
        if category is None or _is_explicitly_closed(tags):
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
        street = " ".join(
            part for part in (
                _location_text(tags.get("addr:housenumber")),
                _location_text(tags.get("addr:street")),
            ) if part
        )
        address = ", ".join(
            part for part in (street, _location_text(tags.get("addr:city"))) if part
        )
        services[category].append({
            "name": (
                _location_text(tags.get("name"))
                or _location_text(tags.get("name:en"))
                or SERVICE_LABELS[category]
            ),
            "lat": place_lat,
            "lng": place_lng,
            "distance_meters": round(distance),
            "address": address,
        })

    for options in services.values():
        options.sort(key=lambda service: service["distance_meters"])
        del options[MAX_NEARBY_OPTIONS:]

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
            search_radius_meters=SEARCH_RADIUS_METERS,
        )
