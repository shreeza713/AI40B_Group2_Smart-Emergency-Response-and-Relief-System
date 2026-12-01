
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
            data = json.load(file)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_data(filename, data):
    with open(filename, "w") as file:
        json.dump(data, file, indent=4)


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
# EMERGENCY SERVICES
# ==========================================

emergency_services = [
    {"name": "Nepal Police", "number": "100",
     "description": "Police emergency assistance"},
    {"name": "Ambulance", "number": "102",
     "description": "Medical emergency assistance"},
    {"name": "Fire Brigade", "number": "101",
     "description": "Fire and rescue assistance"},
    {"name": "Disaster Rescue Hotline", "number": "1234",
     "description": "Disaster emergency assistance"},
    {"name": "Weather and Flood Information", "number": "1155",
     "description": "Weather and flood information"},
    {"name": "Armed Police Force", "number": "1114",
     "description": "Rescue assistance"}
]


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/")
@app.route("/dashboard")
def dashboard():
    return render_template(
        "index.html",
        user=current_user,
        active_page="dashboard"
    )


# ==========================================
# REPORT
# ==========================================

@app.route("/report")
def report():
    return render_template(
        "report.html",
        user=current_user,
        active_page="report"
    )


# ==========================================
# ALERTS
# ==========================================

@app.route("/alerts")
def alerts():

    user_notifications = [
        item for item in notifications
        if item.get("user_id") == current_user["id"]
    ]

    user_checkins = [
        item for item in checkins
        if item.get("user_id") == current_user["id"]
    ]

    user_notifications.reverse()
    user_checkins.reverse()

    return render_template(
        "alerts.html",
        user=current_user,
        notifications=user_notifications,
        contacts=emergency_contacts,
        checkins=user_checkins,
        active_page="alerts"
    )


# ==========================================
# MARK MYSELF AS SAFE
# ==========================================

@app.route("/mark-safe", methods=["POST"])
def mark_safe():

    region = request.form.get("region", "Kathmandu").strip()

    if not region:
        region = "Kathmandu"

    current_time = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    checkin = {
        "id": max(
            [item.get("id", 0) for item in checkins],
            default=0
        ) + 1,
        "user_id": current_user["id"],
        "name": current_user["name"],
        "status": "Safe",
        "region": region,
        "date": current_time
    }

    checkins.append(checkin)
    save_data("checkins.json", checkins)

    for contact in emergency_contacts:

        notification = {
            "user_id": current_user["id"],
            "contact_name": contact["name"],
            "phone": contact["phone"],
            "message": (
                current_user["name"]
                + " has marked themselves SAFE."
            ),
            "date": current_time,
            "status": "Notification recorded"
        }

        notifications.append(notification)

        print("SAFE ALERT:", notification)

    save_data("notifications.json", notifications)

    flash(
        "You are safe! Your check-in has been recorded.",
        "success"
    )

    return redirect(url_for("alerts"))


# ==========================================
# ADD EMERGENCY CONTACT
# ==========================================

@app.route("/add-contact", methods=["POST"])
def add_contact():

    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    relationship = request.form.get("relationship", "").strip()

    if not name or not phone or not relationship:
        flash("Please complete all contact details.", "danger")
        return redirect(url_for("alerts"))

    contact = {
        "id": max(
            [item.get("id", 0) for item in emergency_contacts],
            default=0
        ) + 1,
        "name": name,
        "phone": phone,
        "relationship": relationship
    }

    emergency_contacts.append(contact)
    save_data("contacts.json", emergency_contacts)

    flash("Emergency contact added successfully!", "success")

    return redirect(url_for("alerts"))


# ==========================================
# REQUEST EMERGENCY HELP
# ==========================================

@app.route("/request-help", methods=["POST"])
def request_help():

    emergency_type = request.form.get("emergency_type", "")

    allowed_types = [
        "Medical Emergency",
        "Fire",
        "Flood",
        "Earthquake",
        "Accident",
        "Other"
    ]

    if emergency_type not in allowed_types:
        flash("Please select a valid emergency type.", "danger")
        return redirect(url_for("report"))

    help_request = {
        "id": max(
            [item.get("id", 0) for item in help_requests],
            default=0
        ) + 1,
        "user_id": current_user["id"],
        "name": current_user["name"],
        "emergency_type": emergency_type,
        "status": "Pending",
        "region": "Kathmandu",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    help_requests.append(help_request)
    save_data("help_requests.json", help_requests)

    flash("Your emergency request has been recorded.", "success")

    return redirect(url_for("report"))


# ==========================================
# CHECK-IN HISTORY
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
        checkins=user_checkins,
        user=current_user,
        active_page="alerts"
    )


# ==========================================
# ADMIN
# ==========================================

@app.route("/admin")
def admin():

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

    safe_users = [
        item for item in latest_checkins.values()
        if item.get("status") == "Safe"
    ]

    region_counts = defaultdict(int)

    for item in safe_users:
        region_counts[item["region"]] += 1

    return render_template(
        "admin.html",
        user=current_user,
        total_safe=len(safe_users),
        region_counts=dict(region_counts),
        safe_users=safe_users,
        help_requests=help_requests,
        notifications=notifications,
        active_page="admin"
    )


# ==========================================
# EMERGENCY SERVICES
# ==========================================

@app.route("/emergency-contacts")
def emergency_contacts_page():

    return render_template(
        "report.html",
        user=current_user,
        active_page="report",
        services=emergency_services
    )


# ==========================================
# BLANK SIDEBAR PAGES
# ==========================================

@app.route("/blank/<section>")
def blank_page(section):

    allowed_sections = [
        "dashboard",
        "report",
        "map",
        "incidents",
        "admin",
        "security"
    ]

    if section not in allowed_sections:
        return redirect(url_for("alerts"))

    return render_template(
        "blank.html",
        section=section,
        user=current_user,
        active_page=section
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)
