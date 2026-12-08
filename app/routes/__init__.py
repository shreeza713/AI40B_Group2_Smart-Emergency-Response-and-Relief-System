"""
Register all route blueprints here.
To add a new page:
<<<<<<< HEAD
  1. Create src/routes/my_page.py with `my_page_bp = Blueprint(...)`
=======
  1. Create app/routes/my_page.py with a `RouteGroup` subclass declaring the
     route paths, and expose `my_page_bp = MyPageRoutes(__name__).blueprint`
>>>>>>> origin/main
  2. Import and add `my_page_bp` to ALL_BLUEPRINTS below.
"""

from app.routes.admin import admin_bp
from app.routes.alerts import alerts_bp
from app.routes.auth import auth_bp
<<<<<<< HEAD
=======
from app.routes.base import RouteGroup
>>>>>>> origin/main
from app.routes.dashboard import dashboard_bp
from app.routes.incidents import incidents_bp
from app.routes.map import map_bp
from app.routes.report import report_bp
from app.routes.security import security_bp
<<<<<<< HEAD
=======
from app.routes.tracking import tracking_bp
>>>>>>> origin/main

ALL_BLUEPRINTS = [
    auth_bp,
    dashboard_bp,
    report_bp,
    map_bp,
    incidents_bp,
    alerts_bp,
    admin_bp,
    security_bp,
<<<<<<< HEAD
=======
    tracking_bp,
>>>>>>> origin/main
]
