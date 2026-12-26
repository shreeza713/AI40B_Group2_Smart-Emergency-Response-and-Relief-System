"""Seed complete local test data for ResponZa without duplicating rows.

Run:
    python seed_test_data.py

All test accounts use the password ``Tester@123``. The script does not change
the configured administrator account or existing non-test users.
"""

from datetime import date, datetime, timedelta

from app import create_app
from app.models.announcementmodel import AnnouncementModel
from app.models.donationmodel import DonationModel
from app.models.emergency_report import EmergencyReport
from app.models.feedbackmodel import FeedbackModel
from app.models.guide import PreparednessGuide
from app.models.hazardreportmodel import CommunityHazardModel
from app.models.notificationmodel import NotificationModel
from app.models.notificationpreferencemodel import NotificationPreferenceModel
from app.models.Responsetimemetric import ResponseTimeMetric
from app.models.role import RoleModel
from app.models.sheltermodel import ShelterModel
from app.models.trustedcontactmodel import TrustedContactModel
from app.models.usermessagemodel import UserMessageModel
from app.models.user import User
from app.models.victimlocationmodel import VictimLocationModel
from app.models.volunteerprofilemodel import VolunteerProfileModel
from app.utils.db import get_db_connection

TEST_PASSWORD = "Tester@123"

ALL_ROLES = [
    "public",
    "victim",
    "volunteer",
    "responder",
    "donor",
    "camp_coordinator",
    "hospital_admin",
    "dispatcher",
    "moderator",
    "relief_planner",
    "researcher",
]

TEST_USERS = [
    {
        "key": "tester",
        "full_name": "Responza Tester",
        "email": "tester@responza.test",
        "phone": "9800000101",
        "roles": ALL_ROLES,
    },
    {
        "key": "donor",
        "full_name": "Ramesh Donor",
        "email": "donor@responza.test",
        "phone": "9800000102",
        "roles": ["donor", "public", "victim"],
    },
    {
        "key": "volunteer1",
        "full_name": "Sita Volunteer",
        "email": "volunteer1@responza.test",
        "phone": "9800000103",
        "roles": ["volunteer", "responder"],
    },
    {
        "key": "volunteer2",
        "full_name": "Bikash Volunteer",
        "email": "volunteer2@responza.test",
        "phone": "9800000104",
        "roles": ["volunteer"],
    },
    {
        "key": "coordinator",
        "full_name": "Maya Coordinator",
        "email": "coordinator@responza.test",
        "phone": "9800000105",
        "roles": ["camp_coordinator", "responder"],
    },
    {
        "key": "dispatcher",
        "full_name": "Arjun Dispatcher",
        "email": "dispatcher@responza.test",
        "phone": "9800000106",
        "roles": ["dispatcher", "responder", "moderator"],
    },
]


def fetch_one(sql, params=()):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()
    finally:
        connection.close()


def fetch_all(sql, params=()):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return list(cursor.fetchall() or [])
    finally:
        connection.close()


def execute(sql, params=()):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            affected = cursor.execute(sql, params)
        connection.commit()
        return affected
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def ensure_test_user(spec):
    email = User.normalize_email(spec["email"])
    existing = User.find_by_email(email)
    if existing:
        user_id = existing["id"]
        if not User.verify_password(TEST_PASSWORD, existing.get("password_hash") or ""):
            User.update_password(user_id, TEST_PASSWORD)
        execute(
            """
            UPDATE users
            SET full_name = %s,
                phone = COALESCE(phone, %s),
                role = 'user',
                is_verified = 1,
                failed_login_attempts = 0,
                locked_until = NULL,
                otp_hash = NULL,
                otp_purpose = NULL,
                otp_expires_at = NULL,
                otp_attempts = 0
            WHERE id = %s
            """,
            (spec["full_name"], spec["phone"], user_id),
        )
    else:
        phone_owner = User.find_by_phone(spec["phone"])
        if phone_owner and User.normalize_email(phone_owner.get("email") or "") != email:
            raise RuntimeError(
                f"Seed phone {spec['phone']} already belongs to another account."
            )
        user_id = User.create(
            full_name=spec["full_name"],
            email=email,
            phone=spec["phone"],
            password=TEST_PASSWORD,
            role="user",
            is_verified=1,
        )

    RoleModel.set_user_roles(user_id, spec["roles"])
    return user_id


def ensure_trusted_contact(user_id, name, phone, relationship):
    existing = fetch_one(
        """
        SELECT id FROM trusted_emergency_contacts
        WHERE user_id = %s AND name = %s AND phone = %s
        LIMIT 1
        """,
        (user_id, name, phone),
    )
    if existing:
        return
    TrustedContactModel.create(user_id, name, phone, relationship)


def ensure_guide(title, description, disaster_type, content, admin_id):
    existing = fetch_one(
        "SELECT id FROM preparedness_resources WHERE title = %s LIMIT 1",
        (title,),
    )
    if existing:
        return
    PreparednessGuide.create(
        title=title,
        description=description,
        disaster_type=disaster_type,
        resource_type="Text",
        content=content,
        upload_date=date.today(),
        uploaded_by=admin_id,
    )


def ensure_announcement(title, message, severity, created_by):
    existing = fetch_one(
        "SELECT id FROM site_announcements WHERE title = %s LIMIT 1",
        (title,),
    )
    if existing:
        AnnouncementModel.set_active(existing["id"], True)
        return
    AnnouncementModel.create(title, message, severity, created_by)


def ensure_inventory_item(camp_id, item_name, category, quantity, min_stock, unit, barcode):
    existing = fetch_one(
        """
        SELECT id FROM relief_inventory
        WHERE camp_id = %s AND item_name = %s
        LIMIT 1
        """,
        (camp_id, item_name),
    )
    if existing:
        return existing["id"]

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO relief_inventory
                    (camp_id, item_name, category, quantity, min_stock, unit, barcode)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (camp_id, item_name, category, quantity, min_stock, unit, barcode),
            )
            item_id = cursor.lastrowid
            if quantity > 0:
                cursor.execute(
                    """
                    INSERT INTO inventory_transactions
                        (item_id, movement_type, quantity, notes)
                    VALUES (%s, 'IN', %s, 'Initial stock (seed)')
                    """,
                    (item_id, quantity),
                )
        connection.commit()
        return item_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def ensure_stock_movement(item_id, movement, quantity, notes):
    existing = fetch_one(
        """
        SELECT id FROM inventory_transactions
        WHERE item_id = %s AND notes = %s
        LIMIT 1
        """,
        (item_id, notes),
    )
    if existing:
        return
    if movement == "OUT":
        execute(
            "UPDATE relief_inventory SET quantity = GREATEST(quantity - %s, 0) WHERE id = %s",
            (quantity, item_id),
        )
    else:
        execute(
            "UPDATE relief_inventory SET quantity = quantity + %s WHERE id = %s",
            (quantity, item_id),
        )
    execute(
        """
        INSERT INTO inventory_transactions (item_id, movement_type, quantity, notes)
        VALUES (%s, %s, %s, %s)
        """,
        (item_id, movement, quantity, notes),
    )


def ensure_manager(camp_id, user_id):
    camp = fetch_one(
        "SELECT manager_user_id FROM relief_camps WHERE id = %s LIMIT 1",
        (camp_id,),
    )
    if not camp:
        raise RuntimeError(f"Shelter {camp_id} was not found.")
    if camp.get("manager_user_id") == user_id:
        return
    ok, message = ShelterModel.assign_manager(camp_id, user_id)
    if not ok:
        raise RuntimeError(message)


def ensure_occupant(camp_id, full_name, phone, people_count, registered_by):
    existing = fetch_one(
        """
        SELECT id FROM shelter_occupants
        WHERE shelter_id = %s AND full_name = %s AND phone = %s AND status = 'inside'
        LIMIT 1
        """,
        (camp_id, full_name, phone),
    )
    if existing:
        return
    ok, message = ShelterModel.register_occupant(
        camp_id, full_name, phone, people_count, registered_by
    )
    if not ok:
        raise RuntimeError(message)


def ensure_hazard(
    user_id,
    category,
    description,
    location,
    latitude,
    longitude,
    status,
    moderator_id=None,
    confirmers=(),
):
    existing = fetch_one(
        """
        SELECT id, status FROM community_hazard_reports
        WHERE description = %s
        LIMIT 1
        """,
        (description,),
    )
    if existing:
        hazard_id = existing["id"]
        current_status = existing.get("status")
    else:
        hazard_id = CommunityHazardModel.create(
            user_id, category, description, location, latitude, longitude
        )
        current_status = "pending"

    if status in ("verified", "rejected") and current_status != status:
        CommunityHazardModel.set_status(hazard_id, status, moderator_id)

    if status == "verified":
        for confirmer_id in confirmers:
            CommunityHazardModel.confirm(hazard_id, confirmer_id)
    return hazard_id


def ensure_donation(
    user_id,
    donor_name,
    donation_type,
    note,
    amount=None,
    item_name="",
    quantity=None,
):
    existing = fetch_one(
        "SELECT id FROM donations WHERE note = %s LIMIT 1",
        (note,),
    )
    if existing:
        return existing["id"]
    created = DonationModel.create(
        user_id=user_id,
        donor_name=donor_name,
        donation_type=donation_type,
        amount=amount,
        item_name=item_name,
        quantity=quantity,
        note=note,
    )
    return created["id"]


def ensure_report(
    user_id,
    emergency_type,
    severity,
    description,
    location,
    latitude,
    longitude,
    status,
    assigned_resources,
    age_days,
    victim_location=None,
):
    existing = fetch_one(
        """
        SELECT id, reference_id FROM emergency_reports
        WHERE user_id = %s AND description = %s
        LIMIT 1
        """,
        (user_id, description),
    )
    if existing:
        report_id = existing["id"]
        reference_id = existing["reference_id"]
    else:
        created = EmergencyReport.create(
            user_id=user_id,
            emergency_type=emergency_type,
            severity=severity,
            description=description,
            location=location,
            latitude=latitude,
            longitude=longitude,
        )
        report_id = created["id"]
        reference_id = created["reference_id"]

    submitted_at = datetime.now().replace(microsecond=0) - timedelta(days=age_days)
    execute(
        "UPDATE emergency_reports SET submitted_at = %s WHERE id = %s",
        (submitted_at, report_id),
    )
    EmergencyReport.admin_update(report_id, status, assigned_resources or "")
    if victim_location:
        VictimLocationModel.save(report_id, victim_location[0], victim_location[1], 12)
    return {"id": report_id, "reference_id": reference_id}


def ensure_feedback(user_id, report_reference, rating, comments):
    existing = fetch_one(
        """
        SELECT id FROM response_feedback
        WHERE user_id = %s AND comments = %s
        LIMIT 1
        """,
        (user_id, comments),
    )
    if existing:
        return
    FeedbackModel.create(
        user_id=user_id,
        rating=rating,
        report_reference=report_reference,
        comments=comments,
    )


def ensure_notification(user_id, title, message, area, severity, link):
    existing = fetch_one(
        """
        SELECT id FROM notifications
        WHERE user_id = %s AND title = %s
        LIMIT 1
        """,
        (str(user_id), title),
    )
    if existing:
        return
    NotificationModel.create_notification(
        user_id=user_id,
        title=title,
        message=message,
        area=area,
        severity=severity,
        link=link,
    )


def ensure_conversation(user_id, messages):
    existing = UserMessageModel.list_for_user(user_id)
    if existing:
        return
    for sender_role, body in messages:
        UserMessageModel.create(user_id, body, sender_role)


def seed_response_time_metrics():
    if fetch_one("SELECT COUNT(*) AS total FROM response_time_metrics")["total"] > 0:
        return 0

    regions = {row["name"]: row["id"] for row in fetch_all("SELECT id, name FROM regions")}
    types = {row["name"]: row["id"] for row in fetch_all("SELECT id, name FROM incident_types")}
    region_names = ["Kathmandu", "Lalitpur", "Bhaktapur"]
    type_names = [
        "Fire",
        "Medical Emergency",
        "Road Accident",
        "Flood",
        "Landslide",
        "Earthquake",
    ]
    if not all(name in regions for name in region_names) or not all(
        name in types for name in type_names
    ):
        return 0

    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    created = 0
    for index in range(20):
        region_name = region_names[index % len(region_names)]
        type_name = type_names[index % len(type_names)]
        reported_at = now - timedelta(days=index, hours=index % 5)
        response_minutes = 8 + ((index * 7) % 43)
        ResponseTimeMetric.create(
            region_id=regions[region_name],
            incident_type_id=types[type_name],
            reported_at=reported_at,
            responded_at=reported_at + timedelta(minutes=response_minutes),
        )
        created += 1
    return created


def main():
    app = create_app()
    counts = {}

    with app.app_context():
        admin = fetch_one(
            "SELECT id, full_name FROM users WHERE role = 'admin' ORDER BY id LIMIT 1"
        )
        if not admin:
            raise RuntimeError("No admin account found. Create one before seeding.")
        admin_id = admin["id"]
        admin_name = admin.get("full_name") or "RespONZa Administrator"

        user_ids = {}
        for spec in TEST_USERS:
            user_ids[spec["key"]] = ensure_test_user(spec)
        counts["test_users"] = len(user_ids)

        # Trusted contacts for the main test user.
        tester_id = user_ids["tester"]
        ensure_trusted_contact(tester_id, "Aarav Sharma", "9800000201", "Brother")
        ensure_trusted_contact(tester_id, "Priya Karki", "9800000202", "Neighbor")
        counts["trusted_contacts"] = len(TrustedContactModel.list_for_user(tester_id))

        # Volunteer profiles for the main user and volunteer accounts.
        VolunteerProfileModel.save_for_user(
            tester_id,
            ["first_aid", "logistics"],
            "Community outreach",
            "1",
            "Koteshwor, Kathmandu",
            27.6789,
            85.3490,
        )
        VolunteerProfileModel.save_for_user(
            user_ids["volunteer1"],
            ["medical", "first_aid"],
            "",
            "1",
            "Patan, Lalitpur",
            27.6766,
            85.3170,
        )
        VolunteerProfileModel.save_for_user(
            user_ids["volunteer2"],
            ["search_rescue", "fire_safety"],
            "",
            "0",
            "Bhaktapur",
            27.6710,
            85.4298,
        )
        counts["volunteer_profiles"] = VolunteerProfileModel.list_for_dispatch().__len__()

        # Preparedness guides.
        ensure_guide(
            "Landslide Safety Steps",
            "What to do before, during, and after a landslide.",
            "Landslide",
            "## Before a landslide\n1. Watch for cracks in walls, trees, or the ground.\n2. Move away from steep slopes during heavy rain.\n3. Keep an emergency bag ready.\n\n## During a landslide\n1. Move quickly to higher, stable ground.\n2. Stay away from the path of debris.\n3. Follow official warnings.",
            admin_id,
        )
        ensure_guide(
            "Storm and Extreme Weather Guide",
            "Prepare your home and family for strong wind and heavy rain.",
            "Storm and Extreme Weather",
            "## Before the storm\n1. Secure loose roof sheets and outdoor objects.\n2. Charge phones and keep a torch ready.\n3. Store clean drinking water.\n\n## During the storm\n1. Stay indoors and away from windows.\n2. Do not touch damaged power lines.\n3. Follow local weather updates.",
            admin_id,
        )
        counts["preparedness_resources"] = fetch_one(
            "SELECT COUNT(*) AS total FROM preparedness_resources"
        )["total"]

        # Site-wide announcement.
        ensure_announcement(
            "Monsoon Flood Advisory",
            "Heavy rain is expected in Kathmandu Valley. Avoid flooded roads and follow official updates.",
            "warning",
            admin_name,
        )

        # Community hazards across all moderation states.
        ensure_hazard(
            tester_id,
            "Blocked road",
            "Fallen tree and broken barrier blocking the road near the bus stop",
            "Koteshwor, Kathmandu",
            27.6789,
            85.3490,
            "pending",
        )
        ensure_hazard(
            user_ids["donor"],
            "Structural damage",
            "Cracked wall on an old building leaning toward the footpath",
            "Baneshwor, Kathmandu",
            27.6890,
            85.3430,
            "pending",
        )
        ensure_hazard(
            user_ids["volunteer1"],
            "Flood",
            "Flood water covering the main road near the bridge",
            "Balkhu, Kathmandu",
            27.6833,
            85.3090,
            "verified",
            moderator_id=admin_id,
            confirmers=[
                tester_id,
                user_ids["donor"],
                user_ids["volunteer1"],
                user_ids["volunteer2"],
            ],
        )
        ensure_hazard(
            user_ids["donor"],
            "Fire",
            "Smoke reported from an empty field near the market",
            "Baneshwor, Kathmandu",
            27.6895,
            85.3420,
            "rejected",
            moderator_id=admin_id,
        )
        counts["hazards"] = fetch_one(
            "SELECT COUNT(*) AS total FROM community_hazard_reports"
        )["total"]
        counts["hazard_confirmations"] = fetch_one(
            "SELECT COUNT(*) AS total FROM community_hazard_confirmations"
        )["total"]

        # Emergency reports across types, severities, and statuses.
        reports = {}
        reports["fire"] = ensure_report(
            tester_id,
            "Fire",
            "High",
            "Smoke and flames visible from the second floor of a shop on New Road",
            "New Road, Kathmandu",
            27.7045,
            85.3112,
            "In Progress",
            "Fire Brigade, Ambulance",
            0.2,
            victim_location=(27.7045, 85.3112),
        )
        reports["medical"] = ensure_report(
            tester_id,
            "Medical Emergency",
            "Critical",
            "Elderly man is unconscious and needs urgent medical help near Patan Hospital",
            "Patan Hospital area, Lalitpur",
            27.6680,
            85.3200,
            "Active",
            "Ambulance 102",
            0.5,
            victim_location=(27.6680, 85.3200),
        )
        reports["accident"] = ensure_report(
            user_ids["donor"],
            "Road Accident",
            "Medium",
            "Two motorcycles collided on the highway and one rider has leg injuries",
            "Arniko Highway, Bhaktapur",
            27.6710,
            85.4298,
            "Resolved",
            "Traffic Police, Ambulance",
            3,
        )
        reports["flood"] = ensure_report(
            user_ids["volunteer1"],
            "Flood",
            "High",
            "Rising flood water is entering homes near the river bank in Balkhu",
            "Balkhu, Kathmandu",
            27.6833,
            85.3090,
            "Submitted",
            "",
            1,
            victim_location=(27.6833, 85.3090),
        )
        reports["landslide"] = ensure_report(
            user_ids["volunteer2"],
            "Landslide",
            "High",
            "Mud and stones are sliding onto the road after heavy rain in Kirtipur",
            "Kirtipur hillside, Kathmandu",
            27.6790,
            85.2790,
            "Pending",
            "",
            2,
        )
        reports["collapse"] = ensure_report(
            tester_id,
            "Building Collapse",
            "Critical",
            "Part of an old house has collapsed near Asan and people may be trapped",
            "Asan, Kathmandu",
            27.7077,
            85.3120,
            "Closed",
            "Search and Rescue Team, Ambulance",
            8,
        )
        reports["earthquake"] = ensure_report(
            tester_id,
            "Earthquake",
            "Medium",
            "Strong shaking damaged a school wall and blocked the gate in Suryabinayak",
            "Suryabinayak, Bhaktapur",
            27.6710,
            85.4480,
            "Resolved",
            "NDRRMA Assessment Team",
            12,
        )
        reports["rescue"] = ensure_report(
            user_ids["coordinator"],
            "Rescue Required",
            "Critical",
            "A family is trapped on the roof above the rising river in Bagmati",
            "Bagmati river bank, Kathmandu",
            27.6930,
            85.3210,
            "In Progress",
            "Rescue Team, Nepal Police",
            0.8,
            victim_location=(27.6930, 85.3210),
        )
        reports["other"] = ensure_report(
            user_ids["donor"],
            "Other",
            "Low",
            "A fallen electric pole is blocking the small lane near the ward office in Tokha",
            "Tokha, Kathmandu",
            27.7480,
            85.3260,
            "Closed",
            "Ward Office",
            20,
        )
        reports["spam"] = ensure_report(
            user_ids["donor"],
            "Other",
            "Low",
            "Buy now and win a free prize! Click our website for a cheap loan offer with crypto discount!",
            "Online",
            None,
            None,
            "Pending",
            "",
            0.1,
        )
        counts["reports"] = fetch_one(
            "SELECT COUNT(*) AS total FROM emergency_reports"
        )["total"]
        counts["victim_locations"] = fetch_one(
            "SELECT COUNT(*) AS total FROM victim_locations"
        )["total"]
        counts["report_flags"] = fetch_one(
            "SELECT COUNT(*) AS total FROM report_flags"
        )["total"]

        # Response feedback for resolved or closed reports.
        ensure_feedback(
            user_ids["donor"],
            reports["accident"]["reference_id"],
            5,
            "Ambulance arrived quickly and the team was helpful.",
        )
        ensure_feedback(
            tester_id,
            reports["earthquake"]["reference_id"],
            4,
            "The assessment team checked our school wall the same day.",
        )
        ensure_feedback(
            user_ids["donor"],
            reports["other"]["reference_id"],
            5,
            "The ward office cleared the lane and restored power safely.",
        )
        ensure_feedback(
            user_ids["volunteer1"],
            reports["collapse"]["reference_id"],
            4,
            "Rescue team coordinated well and kept everyone informed.",
        )
        counts["feedback"] = fetch_one(
            "SELECT COUNT(*) AS total FROM response_feedback"
        )["total"]

        # Donations: both cash and in-kind records.
        ensure_donation(
            tester_id,
            "Responza Tester",
            "Cash",
            "Seed donation: cash relief support",
            amount=5000,
        )
        ensure_donation(
            user_ids["donor"],
            "Ramesh Donor",
            "Cash",
            "Seed donation: emergency food fund",
            amount=7000,
        )
        ensure_donation(
            user_ids["donor"],
            "Ramesh Donor",
            "In-kind",
            "Seed donation: winter blankets",
            item_name="Blankets",
            quantity=25,
        )
        ensure_donation(
            tester_id,
            "Responza Tester",
            "In-kind",
            "Seed donation: medical kits",
            item_name="First Aid Kits",
            quantity=10,
        )
        counts["donations"] = fetch_one(
            "SELECT COUNT(*) AS total FROM donations"
        )["total"]

        # Shelters: managers, occupants, and inventory.
        camps = {
            row["camp_name"]: row["id"]
            for row in fetch_all("SELECT id, camp_name FROM relief_camps")
        }
        required_camps = [
            "Kathmandu Relief Camp",
            "Lalitpur Relief Camp",
            "Bhaktapur Relief Camp",
        ]
        for camp_name in required_camps:
            if camp_name not in camps:
                raise RuntimeError(f"Missing shelter: {camp_name}")
        ensure_manager(camps["Kathmandu Relief Camp"], tester_id)
        ensure_manager(camps["Lalitpur Relief Camp"], user_ids["coordinator"])
        ensure_occupant(
            camps["Kathmandu Relief Camp"],
            "Rita Tamang",
            "9800000301",
            4,
            tester_id,
        )
        ensure_occupant(
            camps["Kathmandu Relief Camp"],
            "Bikash Gurung",
            "9800000302",
            3,
            tester_id,
        )
        ensure_occupant(
            camps["Lalitpur Relief Camp"],
            "Sunita Rai",
            "9800000303",
            2,
            user_ids["coordinator"],
        )
        ensure_occupant(
            camps["Bhaktapur Relief Camp"],
            "Kiran Shrestha",
            "9800000304",
            3,
            admin_id,
        )
        execute(
            """
            UPDATE relief_camps c
            SET occupancy = COALESCE((
                SELECT SUM(o.people_count)
                FROM shelter_occupants o
                WHERE o.shelter_id = c.id AND o.status = 'inside'
            ), 0)
            """
        )
        counts["shelter_occupants"] = fetch_one(
            "SELECT COUNT(*) AS total FROM shelter_occupants WHERE status = 'inside'"
        )["total"]

        tarpaulin_id = ensure_inventory_item(
            camps["Kathmandu Relief Camp"],
            "Tarpaulins",
            "Shelter",
            35,
            10,
            "pieces",
            "RSP-INV-0007",
        )
        ensure_inventory_item(
            camps["Lalitpur Relief Camp"],
            "Hygiene Kits",
            "Hygiene",
            12,
            20,
            "kits",
            "RSP-INV-0008",
        )
        ensure_inventory_item(
            camps["Bhaktapur Relief Camp"],
            "Rice",
            "Food",
            50,
            20,
            "packets",
            "RSP-INV-0009",
        )
        ensure_stock_movement(
            tarpaulin_id,
            "OUT",
            5,
            "Seed dispatch: 5 tarpaulins to Ward 5",
        )
        counts["inventory_items"] = fetch_one(
            "SELECT COUNT(*) AS total FROM relief_inventory"
        )["total"]
        counts["inventory_transactions"] = fetch_one(
            "SELECT COUNT(*) AS total FROM inventory_transactions"
        )["total"]

        # Direct messages with the administrator.
        ensure_conversation(
            tester_id,
            [
                ("user", "Hello, I need help tracking my emergency report."),
                (
                    "admin",
                    "Your report is being reviewed. The response team will update the status shortly.",
                ),
                (
                    "user",
                    "Thank you. I also want to know how to collect relief supplies.",
                ),
                (
                    "admin",
                    "Please check the shelter page for available relief camps and contact the camp coordinator.",
                ),
            ],
        )
        ensure_conversation(
            user_ids["donor"],
            [
                ("user", "How can I get a receipt for my donation?"),
                (
                    "admin",
                    "Open Donations in your sidebar to see your receipt number and donation history.",
                ),
            ],
        )
        counts["user_messages"] = fetch_one(
            "SELECT COUNT(*) AS total FROM user_messages"
        )["total"]

        # Notification preferences and inbox notices.
        NotificationPreferenceModel.save(
            tester_id,
            {
                "broadcasts": "1",
                "sos_updates": "1",
                "chat": "1",
                "weather": "1",
                "quiet_hours_enabled": "0",
                "quiet_start": "22:00",
                "quiet_end": "07:00",
            },
        )
        ensure_notification(
            tester_id,
            "Fire report update",
            "Your fire report is in progress. The Fire Brigade is responding.",
            "New Road, Kathmandu",
            "warning",
            "/incidents",
        )
        ensure_notification(
            tester_id,
            "Donation receipt ready",
            "Thank you for your donation. Your digital receipt is now available in the donation ledger.",
            "Kathmandu",
            "info",
            "/workspace/donations",
        )
        ensure_notification(
            tester_id,
            "Shelter beds available",
            "Kathmandu Relief Camp has open beds. Check shelter availability before you travel.",
            "Kathmandu",
            "info",
            "/shelters",
        )
        counts["notifications"] = fetch_one(
            "SELECT COUNT(*) AS total FROM notifications"
        )["total"]

        # Response-time metrics for the admin metrics dashboard.
        counts["new_response_time_metrics"] = seed_response_time_metrics()
        counts["response_time_metrics"] = fetch_one(
            "SELECT COUNT(*) AS total FROM response_time_metrics"
        )["total"]

        # Site announcements total.
        counts["announcements"] = fetch_one(
            "SELECT COUNT(*) AS total FROM site_announcements"
        )["total"]

    print("Seed complete.")
    print("\nTest user logins (all use password: Tester@123):")
    for spec in TEST_USERS:
        roles = ", ".join(spec["roles"])
        print(f"  {spec['email']}  —  {spec['full_name']}  [{roles}]")
    print("\nAdmin login: use the existing configured admin account.")
    print("\nDatabase totals:")
    for key, value in counts.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
