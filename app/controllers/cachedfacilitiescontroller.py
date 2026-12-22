"""Offline map and cached facility controllers (US 3.4)."""

from functools import wraps

from flask import (
    current_app,
    jsonify,
    make_response,
    render_template,
    request,
    send_from_directory,
)
from flask.views import MethodView

from app.models.cachedfacility import CachedFacilityModel
from app.utils.auth_guards import _load_verified_session_user, login_required


def _api_login_required(view_func):
    """Require a signed-in user for JSON APIs and return 401, not a redirect."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        try:
            user, _ = _load_verified_session_user()
        except Exception:
            current_app.logger.exception("Could not verify session for cached facilities API")
            return jsonify(error="Unable to verify your session. Please try again."), 503

        if not user:
            return jsonify(error="Please sign in to load cached facility data."), 401
        return view_func(*args, **kwargs)

    return wrapped


class OfflineMapView(MethodView):
    """Render the offline map and cached facility page."""

    decorators = [login_required]

    def get(self):
        return render_template("offline_map.html", active_nav="map")


class OfflineRegionsView(MethodView):
    """Return the regions that can be downloaded for offline use."""

    decorators = [_api_login_required]

    def get(self):
        try:
            regions = CachedFacilityModel.list_regions()
        except Exception:
            current_app.logger.exception("Could not list offline map regions")
            return jsonify(error="Unable to load map regions."), 500
        return jsonify(regions=regions)


class OfflineBundleView(MethodView):
    """Return cached hospital and shelter data for one region."""

    decorators = [_api_login_required]

    def get(self):
        region_id = (request.args.get("region") or "").strip()
        try:
            bundle = CachedFacilityModel.build_bundle(region_id)
        except Exception:
            current_app.logger.exception("Could not build offline map bundle")
            return jsonify(error="Unable to load this region."), 500

        if bundle is None:
            if not region_id:
                return jsonify(error="Choose a region to download."), 400
            return jsonify(error="Region not found."), 404
        return jsonify(bundle)


class OfflineNearestView(MethodView):
    """Return nearest cached facilities for a position (straight line)."""

    decorators = [_api_login_required]

    def get(self):
        try:
            lat = float(request.args.get("lat"))
            lng = float(request.args.get("lng"))
        except (TypeError, ValueError):
            return jsonify(error="Send latitude and longitude as numbers."), 400
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            return jsonify(error="Latitude or longitude is out of range."), 400

        region_id = (request.args.get("region") or "").strip() or None
        if region_id and CachedFacilityModel.build_bundle(region_id) is None:
            return jsonify(error="Region not found."), 404

        try:
            limit = int(request.args.get("limit", 5))
        except (TypeError, ValueError):
            limit = 5
        limit = min(max(limit, 1), 20)

        try:
            facilities = CachedFacilityModel.nearest_facilities(
                lat, lng, region_id, limit
            )
        except Exception:
            current_app.logger.exception("Could not find nearest cached facilities")
            return jsonify(error="Unable to find nearby facilities."), 500
        return jsonify(facilities=facilities)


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
