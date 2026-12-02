"""
Register all route blueprints here.
To add a new page:
  1. Create src/routes/my_page.py with `my_page_bp = Blueprint(...)`
  2. Import and add `my_page_bp` to ALL_BLUEPRINTS below.
"""

from src.routes.admin import admin_bp
from src.routes.alerts import alerts_bp
from src.routes.auth import auth_bp
from src.routes.dashboard import dashboard_bp
from src.routes.incidents import incidents_bp
from src.routes.map import map_bp
from src.routes.report import report_bp
from src.routes.security import security_bp

ALL_BLUEPRINTS = [
    auth_bp,
    dashboard_bp,
    report_bp,
    map_bp,
    incidents_bp,
    alerts_bp,
    admin_bp,
    security_bp,
]
