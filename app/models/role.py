"""User roles and role-based feature access (User Story 1.5 and persona stories).

Each regular account can choose one or more roles in profile settings.  The
account role column still decides the portal (user or admin).  Administrators
always get every feature and every data page, regardless of selected roles.
"""

from app.utils.db import get_db_connection


ROLE_CATALOG = (
    {
        "key": "public",
        "name": "Public / Community Member",
        "description": "Report hazards, view alerts, find safe facilities and read guides.",
        "story": "1.5",
    },
    {
        "key": "victim",
        "name": "Victim / Displaced Person",
        "description": "Trigger SOS, submit reports, track help and chat with responders.",
        "story": "1.5",
    },
    {
        "key": "volunteer",
        "name": "Volunteer",
        "description": "Register skills and availability for relief tasks.",
        "story": "7.1",
    },
    {
        "key": "responder",
        "name": "Responder",
        "description": "View incident queues, victim locations, assignments and chat.",
        "story": "3.1",
    },
    {
        "key": "donor",
        "name": "Donor",
        "description": "Make cash or in-kind donations and view the public ledger.",
        "story": "7.2",
    },
    {
        "key": "camp_coordinator",
        "name": "Relief Camp Coordinator",
        "description": "Monitor relief supply stock and shelter occupancy.",
        "story": "6.1",
    },
    {
        "key": "hospital_admin",
        "name": "Hospital Administrator",
        "description": "View hospital, bed and ambulance availability.",
        "story": "6.3",
    },
    {
        "key": "dispatcher",
        "name": "Dispatcher",
        "description": "Review incoming reports, severity and responder assignments.",
        "story": "8.1",
    },
    {
        "key": "moderator",
        "name": "Moderator",
        "description": "Check hazard, spam and false report flags.",
        "story": "8.4",
    },
    {
        "key": "relief_planner",
        "name": "Relief Planner",
        "description": "View disaster risk scores and response trends.",
        "story": "8.5",
    },
    {
        "key": "researcher",
        "name": "Researcher / NGO",
        "description": "Export anonymized incident data for study.",
        "story": "9.3",
    },
)

SELECTABLE_ROLE_KEYS = tuple(role["key"] for role in ROLE_CATALOG)
_ROLE_BY_KEY = {role["key"]: role for role in ROLE_CATALOG}

# Every regular account starts as a victim. Extra roles add more features.
DEFAULT_ROLE_KEY = "victim"

# Feature catalog.  ``roles`` lists the selectable roles that receive the
# feature.  Admin accounts always receive every feature.
FEATURE_CATALOG = (
    {
        "key": "sos",
        "label": "SOS Alert",
        "description": "Trigger one-tap, voice or silent SOS with your GPS location.",
        "story": "1.1",
        "endpoint": "report.sos",
        "roles": ("victim", "public"),
    },
    {
        "key": "emergency_report",
        "label": "Structured emergency report",
        "description": "Submit emergency or hazard reports with photos or video.",
        "story": "2.1 / 2.2 / 2.3",
        "endpoint": "report.emergency",
        "roles": ("victim", "public", "volunteer"),
    },
    {
        "key": "offline_report",
        "label": "Offline and SMS reporting",
        "description": "Report emergencies without internet and sync when back online.",
        "story": "2.4",
        "endpoint": "offline_report.index",
        "roles": ("victim", "volunteer", "responder"),
    },
    {
        "key": "trusted_contacts",
        "label": "Trusted emergency contacts",
        "description": "Manage up to five trusted contacts for automatic SOS alerts.",
        "story": "1.3",
        "endpoint": "user.profile",
        "roles": ("victim", "public"),
    },
    {
        "key": "alerts",
        "label": "Disaster alerts and heatmaps",
        "description": "View official warnings, heatmaps and community alert levels.",
        "story": "4.1 / 4.2",
        "endpoint": "alerts.index",
        "roles": SELECTABLE_ROLE_KEYS,
    },
    {
        "key": "safe_checkin",
        "label": "I am safe check-in",
        "description": "Mark yourself safe in one tap and notify your contacts.",
        "story": "4.3",
        "endpoint": "alerts.notifications",
        "roles": SELECTABLE_ROLE_KEYS,
    },
    {
        "key": "guides",
        "label": "Preparedness guides and first aid",
        "description": "Read and download guides, training materials and first-aid steps.",
        "story": "4.4 / 8.2",
        "endpoint": "guides.index",
        "roles": SELECTABLE_ROLE_KEYS,
    },
    {
        "key": "map",
        "label": "Map, facilities and safe routes",
        "description": "Find nearby hospitals and shelters and avoid blocked roads.",
        "story": "3.2 / 3.3",
        "endpoint": "map.index",
        "roles": SELECTABLE_ROLE_KEYS,
    },
    {
        "key": "offline_map",
        "label": "Offline maps and cached facilities",
        "description": "Use downloaded maps and cached facility data during outages.",
        "story": "3.4",
        "endpoint": "cached_facilities.page",
        "roles": ("victim", "volunteer", "responder"),
    },
    {
        "key": "security",
        "label": "Security, consent and data deletion",
        "description": "Review encryption status, sharing consent and account deletion.",
        "story": "1.2",
        "endpoint": "security.index",
        "roles": SELECTABLE_ROLE_KEYS,
    },
    {
        "key": "tracking",
        "label": "Emergency request tracking",
        "description": "Follow your request status and see responder progress.",
        "story": "5.2",
        "endpoint": "report.emergency",
        "roles": ("public", "victim", "responder", "dispatcher"),
    },
    {
        "key": "incident_chat",
        "label": "Responder chat",
        "description": "Chat with your assigned responder and share live location.",
        "story": "5.1",
        "endpoint": "incidents.index",
        "roles": ("victim", "responder", "dispatcher"),
    },
    {
        "key": "volunteer_registration",
        "label": "Volunteer registration",
        "description": "Register skills, availability and service location.",
        "story": "7.1",
        "endpoint": "user.volunteer_registration",
        "roles": ("volunteer",),
    },
    {
        "key": "shelters",
        "label": "Shelter availability",
        "description": "Check relief camp capacity and occupancy in real time.",
        "story": "6.2",
        "endpoint": "shelters.index",
        "roles": (
            "public",
            "victim",
            "responder",
            "camp_coordinator",
            "hospital_admin",
            "relief_planner",
        ),
    },
    {
        "key": "donations",
        "label": "Cash and in-kind donations",
        "description": "Record donations, create receipts and view the public ledger.",
        "story": "7.2",
        "endpoint": "roles.donations",
        "roles": SELECTABLE_ROLE_KEYS,
    },
    {
        "key": "feedback",
        "label": "Response feedback",
        "description": "Rate a resolved emergency response with a 1 to 5 star score.",
        "story": "10.1",
        "endpoint": "roles.feedback",
        "roles": ("public", "victim"),
    },
    {
        "key": "hospital_resources",
        "label": "Hospital and ambulance availability",
        "description": "View hospital beds, ambulances and blood stock before transport.",
        "story": "6.3",
        "endpoint": "hospital_resources",
        "roles": (
            "victim",
            "public",
            "responder",
            "dispatcher",
            "hospital_admin",
            "camp_coordinator",
        ),
    },
    {
        "key": "inventory",
        "label": "Relief supply inventory",
        "description": "Monitor camp stock, low-stock alerts and stock movement.",
        "story": "6.1",
        "endpoint": "inventory.index",
        "roles": ("camp_coordinator",),
    },
    {
        "key": "responder_tasks",
        "label": "Responder assignments",
        "description": "View assigned incidents and accept or decline tasks.",
        "story": "8.3",
        "endpoint": "roles.assignments",
        "roles": ("responder", "dispatcher"),
    },
    {
        "key": "moderation",
        "label": "Hazard and report moderation",
        "description": "Review hazards, spam flags and urgent language reports.",
        "story": "8.4",
        "endpoint": "incidents.index",
        "roles": ("moderator",),
    },
    {
        "key": "risk_scores",
        "label": "Disaster risk and response trends",
        "description": "Review risk zones, response metrics and historical trends.",
        "story": "8.5 / 9.2",
        "endpoint": "roles.analytics",
        "roles": ("relief_planner", "dispatcher", "researcher"),
    },
    {
        "key": "predictive_risk",
        "label": "Predictive disaster risk scores",
        "description": "View regional risk scores from incident history and live weather, and pre-position resources.",
        "story": "8.5",
        "endpoint": "roles.risk_scores",
        "roles": ("relief_planner",),
    },
    {
        "key": "analytics_export",
        "label": "Anonymized incident export",
        "description": "Export filtered incident data as CSV without personal details.",
        "story": "9.3",
        "endpoint": "roles.analytics",
        "roles": ("researcher", "relief_planner", "dispatcher"),
    },
)

_FEATURE_BY_KEY = {feature["key"]: feature for feature in FEATURE_CATALOG}


class RoleModel:
    """Store selected roles per user and resolve the features they unlock."""

    DEFAULT_ROLE_KEY = DEFAULT_ROLE_KEY

    @staticmethod
    def ensure_schema():
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO roles (role_name, description) VALUES
                        ('public', 'Public / Community Member'),
                        ('victim', 'Victim / Displaced Person'),
                        ('volunteer', 'Volunteer'),
                        ('responder', 'Responder'),
                        ('donor', 'Donor'),
                        ('camp_coordinator', 'Relief Camp Coordinator'),
                        ('hospital_admin', 'Hospital Administrator'),
                        ('dispatcher', 'Dispatcher'),
                        ('moderator', 'Moderator'),
                        ('relief_planner', 'Relief Planner'),
                        ('researcher', 'Researcher / NGO')
                    ON DUPLICATE KEY UPDATE description = VALUES(description)
                    """
                )
                try:
                    cursor.execute("SHOW COLUMNS FROM relief_camps LIKE 'occupancy'")
                    if not cursor.fetchone():
                        cursor.execute(
                            "ALTER TABLE relief_camps ADD COLUMN occupancy INT NOT NULL DEFAULT 0"
                        )
                except Exception:
                    # The setup can run before relief_camps exists on a fresh DB.
                    pass
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS user_roles (
                        user_id INT NOT NULL,
                        role_name VARCHAR(20) NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, role_name),
                        KEY idx_user_roles_role (role_name),
                        CONSTRAINT fk_user_roles_user
                            FOREIGN KEY (user_id) REFERENCES users (id)
                            ON DELETE CASCADE ON UPDATE CASCADE,
                        CONSTRAINT fk_user_roles_role
                            FOREIGN KEY (role_name) REFERENCES roles (role_name)
                            ON DELETE CASCADE ON UPDATE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                      COLLATE=utf8mb4_unicode_ci
                    """
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def is_valid_role(role_key: str) -> bool:
        return role_key in _ROLE_BY_KEY

    @staticmethod
    def normalize_roles(roles) -> list:
        """Return unique, valid selectable role keys in catalog order."""
        if isinstance(roles, str):
            roles = [roles]
        chosen = set()
        for role in roles or []:
            if isinstance(role, str) and role in _ROLE_BY_KEY:
                chosen.add(role)
        return [key for key in SELECTABLE_ROLE_KEYS if key in chosen]

    @staticmethod
    def get_user_roles(user_id, account_role: str = "user") -> list:
        """Return effective role keys. Admin gets every role."""
        if (account_role or "").lower() == "admin":
            return list(SELECTABLE_ROLE_KEYS)
        if not user_id:
            return [DEFAULT_ROLE_KEY]

        try:
            connection = get_db_connection()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT role_name FROM user_roles WHERE user_id = %s",
                        (user_id,),
                    )
                    rows = cursor.fetchall() or []
            finally:
                connection.close()
        except Exception:
            # During testing or before migration, fall back to the default role.
            return [DEFAULT_ROLE_KEY]

        keys = RoleModel.normalize_roles(
            [row.get("role_name") for row in rows if isinstance(row, dict)]
        )
        # Accounts with no saved roles keep the default victim features.
        return keys or [DEFAULT_ROLE_KEY]

    @staticmethod
    def set_user_roles(user_id: int, roles) -> list:
        """Replace a regular user's selected roles. Returns saved keys."""
        clean_roles = RoleModel.normalize_roles(roles)
        if not clean_roles:
            clean_roles = [DEFAULT_ROLE_KEY]

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM user_roles WHERE user_id = %s",
                    (user_id,),
                )
                for role_key in clean_roles:
                    cursor.execute(
                        """
                        INSERT INTO user_roles (user_id, role_name)
                        VALUES (%s, %s)
                        """,
                        (user_id, role_key),
                    )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return clean_roles

    @staticmethod
    def get_role_catalog() -> list:
        return [dict(role) for role in ROLE_CATALOG]

    @staticmethod
    def get_role_labels(role_keys) -> list:
        return [
            _ROLE_BY_KEY[key]["name"]
            for key in RoleModel.normalize_roles(role_keys)
            if key in _ROLE_BY_KEY
        ]

    @staticmethod
    def get_feature(feature_key: str):
        return _FEATURE_BY_KEY.get(feature_key)

    @staticmethod
    def features_for(account_role: str, role_keys) -> list:
        """Return feature dicts for the selected roles. Admin gets all."""
        if (account_role or "").lower() == "admin":
            return [dict(feature) for feature in FEATURE_CATALOG]
        keys = set(RoleModel.normalize_roles(role_keys)) or {DEFAULT_ROLE_KEY}
        return [
            dict(feature)
            for feature in FEATURE_CATALOG
            if keys.intersection(feature["roles"])
        ]

    @staticmethod
    def feature_keys_for(account_role: str, role_keys) -> set:
        return {
            feature["key"]
            for feature in RoleModel.features_for(account_role, role_keys)
        }

    @staticmethod
    def can_access(account_role: str, role_keys, feature_key: str) -> bool:
        if (account_role or "").lower() == "admin":
            return feature_key in _FEATURE_BY_KEY
        feature = _FEATURE_BY_KEY.get(feature_key)
        if not feature:
            return False
        keys = set(RoleModel.normalize_roles(role_keys)) or {DEFAULT_ROLE_KEY}
        return bool(keys.intersection(feature["roles"]))
