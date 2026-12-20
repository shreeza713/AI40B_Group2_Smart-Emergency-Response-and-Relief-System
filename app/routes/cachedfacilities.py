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
        ("/map/offline", OfflineMapView, "page"),
        ("/map/offline/api/regions", OfflineRegionsView, "regions"),
        ("/map/offline/api/bundle", OfflineBundleView, "bundle"),
        ("/map/offline/api/nearest", OfflineNearestView, "nearest"),
        ("/sw.js", ServiceWorkerView, "service_worker"),
    )


cached_facilities_bp = CachedFacilitiesRoutes(__name__).blueprint
