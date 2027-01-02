"""
Register all route blueprints here.
"""

from app.routes.admin import admin_bp
from app.routes.api_predictive import bp as api_predictive_bp
from app.routes.api_risk_scores import bp as api_risk_scores_bp
from app.routes.adminannouncements import admin_announcements_bp
from app.routes.adminmessages import admin_messages_bp
from app.routes.adminresponders import admin_responders_bp
from app.routes.adminshelters import admin_shelters_bp
from app.routes.adminreports import admin_reports_bp
from app.routes.adminusers import admin_users_bp
from app.routes.alerts import alerts_bp
from app.routes.auth import auth_bp
from app.routes.cachedfacilities import cached_facilities_bp
from app.routes.base import RouteGroup
from app.routes.dashboard import dashboard_bp
from app.routes.first_aid import first_aid_bp
from app.routes.guides import guides_bp
from app.routes.hazards import hazards_bp
from app.routes.incidents import incidents_bp
from app.routes.inventory import inventory_bp
from app.routes.map import map_bp
from app.routes.metrics_api import bp as metrics_api_bp
from app.routes.notificationpreferences import notification_preferences_bp
from app.routes.offlinereport import offline_report_bp
from app.routes.report import report_bp
from app.routes.roles import roles_bp
from app.routes.security import security_bp
from app.routes.shelters import shelters_bp
from app.routes.tracking import tracking_bp
from app.routes.trustedcontacts import trusted_contacts_bp
from app.routes.responders import responders_bp
from app.routes.victimlocation import victim_location_bp
from app.routes.userroutes import user_bp
from app.routes.usermessages import user_messages_bp

ALL_BLUEPRINTS = [
    auth_bp,
    cached_facilities_bp,
    dashboard_bp,
    report_bp,
    offline_report_bp,
    map_bp,
    incidents_bp,
    inventory_bp,
    alerts_bp,
    admin_bp,
    admin_users_bp,
    admin_reports_bp,
    admin_announcements_bp,
    admin_messages_bp,
    admin_responders_bp,
    admin_shelters_bp,
    guides_bp,
    hazards_bp,
    first_aid_bp,
    security_bp,
    tracking_bp,
    trusted_contacts_bp,
    notification_preferences_bp,
    responders_bp,
    victim_location_bp,
    shelters_bp,
    roles_bp,
    user_bp,
    user_messages_bp,
    api_risk_scores_bp,
    api_predictive_bp,
    metrics_api_bp,
]
