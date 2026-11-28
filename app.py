
from flask import Flask, render_template, redirect, url_for, flash, request
from datetime import datetime
from collections import defaultdict
import json
import os

app = Flask(__name__)
app.secret_key = "responza-secret-key"


# ==========================================
# JSON STORAGE
# ==========================================

def load_data(filename):
    if not os.path.exists(filename):
        save_data(filename, [])
        return []

    try:
        with open(filename, "r") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return []


def save_data(filename, data):
    with open(filename, "w") as file:
        json.dump(data, file, indent=4)


# Load existing records
checkins = load_data("checkins.json")
emergency_contacts = load_data("contacts.json")
notifications = load_data("notifications.json")
help_requests = load_data("help_requests.json")


# ==========================================
# DEMO USER
# ==========================================

current_user = {
    "id": "user_001",
    "name": "Sashank Joshi"
}


# ==========================================
# NEPAL EMERGENCY SERVICES
# ==========================================

emergency_services = [
    {
        "name": "Nepal Police",
        "number": "100",
        "description": "Police emergency assistance",
        "category": "Police"
    },
    {
        "name": "Ambulance",
        "number": "102",
        "description": "Medical emergency and ambulance",
        "category": "Medical"
    },
    {
        "name": "Fire Brigade",
        "number": "101",
        "description": "Fire and rescue assistance",
        "category": "Fire"
    },
    {
        "name": "Disaster Rescue Hotline",
        "number": "1234",
        "description": "Flood rescue and disaster emergency assistance",
        "category": "Disaster"
    },
    {
        "name": "Weather and Flood Information",
        "number": "1155",
        "description": "Weather forecasts and flood information",
        "category": "Flood"
    },
    {
        "name": "Armed Police Force",
        "number": "1114",
        "description": "Armed Police Force emergency support",
        "category": "Rescue"
    }
]


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/")
@app.route("/dashboard")
def dashboard():
    return render_template(
        "index.html",
        contacts=emergency_contacts
    )


# ==========================================
# 1. MARK MYSELF AS SAFE
# ==========================================

@app.route("/mark-safe", methods=["POST"])
def mark_safe():

    region = request.form.get("region", "Kathmandu")
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    checkin = {
        "id": len(checkins) + 1,
        "user_id": current_user["id"],
        "name": current_user["name"],
        "status": "Safe",
        "region": region,
        "date": current_time
    }

    # Save check-in
    checkins.append(checkin)
    save_data("checkins.json", checkins)

    # Record notifications for emergency contacts
    for contact in emergency_contacts:

        notification = {
            "user_id": current_user["id"],
            "contact_name": contact["name"],
            "phone": contact["phone"],
            "message": (
                current_user["name"]
                + " has marked themselves SAFE. Check-in time: "
                + current_time
            ),
            "date": current_time,
            "status": "Notification recorded"
        }

        notifications.append(notification)

        print("\n========== RESPONZA SAFE ALERT ==========")
        print("Contact:", contact["name"])
        print("Phone:", contact["phone"])
        print(notification["message"])
        print("=========================================\n")

    save_data("notifications.json", notifications)

    flash(
        "You are safe! Your check-in has been recorded "
        "and notification records have been created.",
        "success"
    )

    return redirect(url_for("dashboard"))


# ==========================================
# 2. ADD EMERGENCY CONTACT
# ==========================================

@app.route("/add-contact", methods=["POST"])
def add_contact():

    # Support both versions of the HTML form
    name = (
        request.form.get("name")
        or request.form.get("contact_name", "")
    ).strip()

    phone = (
        request.form.get("phone")
        or request.form.get("contact_phone", "")
    ).strip()

    relationship = request.form.get("relationship", "").strip()

    if not name or not phone or not relationship:
        flash("Please fill in all emergency contact details.", "danger")
        return redirect(url_for("dashboard"))

    contact = {
        "id": len(emergency_contacts) + 1,
        "name": name,
        "phone": phone,
        "relationship": relationship
    }

    emergency_contacts.append(contact)
    save_data("contacts.json", emergency_contacts)

    flash("Emergency contact added successfully!", "success")

    return redirect(url_for("dashboard"))


# ==========================================
# 3. REQUEST HELP / SOS
# ==========================================

@app.route("/request-help", methods=["POST"])
def request_help():

    emergency_type = request.form.get(
        "emergency_type",
        "General Emergency"
    )

    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    help_request = {
        "id": len(help_requests) + 1,
        "user_id": current_user["id"],
        "name": current_user["name"],
        "emergency_type": emergency_type,
        "status": "Pending",
        "region": "Kathmandu",
        "date": current_time
    }

    help_requests.append(help_request)
    save_data("help_requests.json", help_requests)

    flash(
        "Your help request has been recorded.",
        "danger"
    )

    return redirect(url_for("dashboard"))


# ==========================================
# 4. CHECK-IN HISTORY
# ==========================================

@app.route("/history")
def history():

    user_checkins = [
        item for item in checkins
        if item.get("user_id") == current_user["id"]
    ]

    user_checkins.reverse()

    return render_template(
        "history.html",
        checkins=user_checkins
    )


# ==========================================
# 5. ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
def admin():

    # Find latest check-in for each user
    latest_checkins = {}

    for item in checkins:

        user_id = item.get("user_id")

        if user_id is None:
            continue

        if (
            user_id not in latest_checkins
            or item["date"] > latest_checkins[user_id]["date"]
        ):
            latest_checkins[user_id] = item

    # Count currently safe users
    safe_users = [
        item for item in latest_checkins.values()
        if item["status"] == "Safe"
    ]

    total_safe = len(safe_users)

    # Count safe users by region
    region_counts = defaultdict(int)

    for item in safe_users:
        region_counts[item["region"]] += 1

    return render_template(
        "admin.html",
        total_safe=total_safe,
        region_counts=dict(region_counts),
        regions=dict(region_counts),
        safe_users=safe_users,
        help_requests=help_requests,
        notifications=notifications
    )


# ==========================================
# 6. NEPAL EMERGENCY CONTACTS PAGE
# ==========================================

@app.route("/emergency-contacts")
def emergency_contacts_page():

    return render_template(
        "emergency_contacts.html",
        services=emergency_services
    )


# ==========================================
# RUN FLASK APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)
