"""Role workspace and role-specific feature routes (/workspace)."""

from app.controllers.rolecontroller import (
    RoleAnalyticsExportView,
    RoleAnalyticsView,
    RoleAssignmentActionView,
    RoleAssignmentsView,
    RoleDonationsView,
    RoleDonationReviewView,
    RoleDonationSettingsView,
    RoleFeedbackView,
    RoleSheltersView,
    RoleWorkspaceView,
)
from app.controllers.risk_scorescontroller import RiskScoresView
from app.routes.base import RouteGroup


class RoleRoutes(RouteGroup):
    name = "roles"
    url_prefix = "/workspace"

    routes = (
        ("/", RoleWorkspaceView, "workspace", {"strict_slashes": False}),
        ("/shelters", RoleSheltersView, "shelters"),
        ("/donations", RoleDonationsView, "donations", {"methods": ["GET", "POST"]}),
        (
            "/donations/<int:donation_id>/review",
            RoleDonationReviewView,
            "donation_review",
            {"methods": ["POST"]},
        ),
        (
            "/donations/settings",
            RoleDonationSettingsView,
            "donation_settings",
            {"methods": ["POST"]},
        ),
        ("/feedback", RoleFeedbackView, "feedback", {"methods": ["GET", "POST"]}),
        ("/risk-scores", RiskScoresView, "risk_scores"),
        ("/analytics", RoleAnalyticsView, "analytics"),
        ("/analytics/export.csv", RoleAnalyticsExportView, "analytics_export"),
        ("/assignments", RoleAssignmentsView, "assignments"),
        (
            "/assignments/<int:assignment_id>/respond",
            RoleAssignmentActionView,
            "assignment_action",
            {"methods": ["POST"]},
        ),
    )


roles_bp = RoleRoutes(__name__).blueprint
