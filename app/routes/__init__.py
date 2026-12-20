"""
Register all route blueprints here.
To add a new page:
  1. Create app/routes/my_page.py with a `RouteGroup` subclass declaring the
     route paths, and expose `my_page_bp = MyPageRoutes(__name__).blueprint`
  2. Import and add `my_page_bp` to ALL_BLUEPRINTS below.
"""

from app.routes.admin import admin_bp
from app.routes.alerts import alerts_bp
from app.routes.auth import auth_bp
from app.routes.cachedfacilities import cached_facilities_bp
from app.routes.base import RouteGroup
from app.routes.dashboard import dashboard_bp
from app.routes.guides import guides_bp
from app.routes.incidents import incidents_bp
from app.routes.map import map_bp
from app.routes.report import report_bp
from app.routes.security import security_bp
from app.routes.tracking import tracking_bp
from app.routes.responders import responders_bp
from app.routes.victimlocation import victim_location_bp

ALL_BLUEPRINTS = [
    auth_bp,
    cached_facilities_bp,
    dashboard_bp,
    report_bp,
    map_bp,
    incidents_bp,
    alerts_bp,
    admin_bp,
    guides_bp,
    security_bp,
    tracking_bp,
    responders_bp,
    victim_location_bp,
]
