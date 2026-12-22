"""Route paths for offline maps and cached facilities (US 3.4)."""

from app.controllers.cachedfacilitiescontroller import (
    OfflineBundleView,
    OfflineMapView,
    OfflineNearestView,
    OfflineRegionsView,
    ServiceWorkerView,
)
from app.routes.base import RouteGroup


class CachedFacilitiesRoutes(RouteGroup):
    name = "cached_facilities"
    routes = (
        (
            "/map/offline",
            OfflineMapView,
            "page",
            {"methods": ["GET"], "strict_slashes": False},
        ),
        (
            "/map/offline/api/regions",
            OfflineRegionsView,
            "regions",
            {"methods": ["GET"]},
        ),
        (
            "/map/offline/api/bundle",
            OfflineBundleView,
            "bundle",
            {"methods": ["GET"]},
        ),
        (
            "/map/offline/api/nearest",
            OfflineNearestView,
            "nearest",
            {"methods": ["GET"]},
        ),
        ("/sw.js", ServiceWorkerView, "service_worker", {"methods": ["GET"]}),
    )


cached_facilities_bp = CachedFacilitiesRoutes(__name__).blueprint
