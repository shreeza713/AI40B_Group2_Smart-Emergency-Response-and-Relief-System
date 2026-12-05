from app.routes.incidents import incidents_bp
from app.routes.pages import PLACEHOLDER_BLUEPRINTS
from app.routes.report import report_bp

ALL_BLUEPRINTS = [
    report_bp,
    incidents_bp,
    *PLACEHOLDER_BLUEPRINTS,
]
