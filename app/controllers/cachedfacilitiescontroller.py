"""Offline map and cached facility controllers (US 3.4)."""

from flask import current_app, jsonify, make_response, render_template, request, send_from_directory
from flask.views import MethodView

from app.utils.auth_guards import login_required
from app.utils.cachedfacilities import (
    build_bundle,
    list_regions,
    nearest_facilities,
)


class OfflineMapView(MethodView):
    """Render the offline map and cached facility page."""

    decorators = [login_required]

    def get(self):
        return render_template("offline_map.html", active_nav="map")


class OfflineRegionsView(MethodView):
    """Return the regions that can be downloaded for offline use."""

    def get(self):
        return jsonify(regions=list_regions())


class OfflineBundleView(MethodView):
    """Return cached hospital and shelter data for one region."""

    def get(self):
        region_id = (request.args.get("region") or "").strip()
        bundle = build_bundle(region_id)
        if bundle is None:
            if not region_id:
                return jsonify(error="Choose a region to download."), 400
            return jsonify(error="Region not found."), 404
        return jsonify(bundle)


class OfflineNearestView(MethodView):
    """Return nearest cached facilities for a position (straight line)."""

    def get(self):
        try:
            lat = float(request.args.get("lat"))
            lng = float(request.args.get("lng"))
        except (TypeError, ValueError):
            return jsonify(error="Send latitude and longitude as numbers."), 400
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            return jsonify(error="Latitude or longitude is out of range."), 400
        region_id = (request.args.get("region") or "").strip() or None
        try:
            limit = int(request.args.get("limit", 5))
        except (TypeError, ValueError):
            limit = 5
        limit = min(max(limit, 1), 20)
        return jsonify(
            facilities=nearest_facilities(lat, lng, region_id, limit)
        )


class ServiceWorkerView(MethodView):
    """Serve the offline service worker from the site root for full scope."""

    def get(self):
        response = make_response(
            send_from_directory(
                current_app.static_folder,
                "js/service_worker.js",
                mimetype="application/javascript",
            )
        )
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
        return response
