
from flask import Flask, render_template, redirect, url_for, flash, request
from datetime import datetime

app = Flask(__name__)
app.secret_key = "responza-secret-key"


# =====================================
# TEMPORARY STORAGE (NO MYSQL)
# =====================================

checkins = []
emergency_contacts = []
help_requests = []


# =====================================
# NEPAL EMERGENCY SERVICES
# =====================================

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


# =====================================
# DASHBOARD ROUTE
# =====================================

@app.route("/")
@app.route("/dashboard")
def dashboard():

    return render_template(
        "index.html",
        contacts=emergency_contacts
    )


# =====================================
# MARK MYSELF AS SAFE
# =====================================

@app.route("/mark-safe", methods=["POST"])
def mark_safe():

    checkin = {
        "name": "Sashank Joshi",
        "status": "Safe",
        "region": "Kathmandu",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "time": datetime.now().strftime("%I:%M %p")
    }

    checkins.append(checkin)

    print("Safety notification prepared for:", emergency_contacts)

    flash(
        "You are safe! Your check-in has been recorded.",
        "success"
    )

    return redirect(url_for("dashboard"))


# =====================================
# REQUEST HELP ROUTE
# =====================================

@app.route("/request-help", methods=["POST"])
def request_help():

    help_request = {
        "name": "Sashank Joshi",
        "status": "Needs Help",
        "region": "Kathmandu",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "time": datetime.now().strftime("%I:%M %p")
    }

    help_requests.append(help_request)

    print("HELP REQUEST RECEIVED!")
    print(help_request)

    print("Emergency contacts:", emergency_contacts)

    flash(
        "Your help request has been recorded. Contact an emergency service below.",
        "danger"
    )

    return redirect(url_for("emergency_contacts_page"))


# =====================================
# ADD EMERGENCY CONTACT
# =====================================

@app.route("/add-contact", methods=["POST"])
def add_contact():

    name = request.form.get("contact_name", "").strip()
    phone = request.form.get("contact_phone", "").strip()
    relationship = request.form.get("relationship", "").strip()

    if not name or not phone or not relationship:

        flash(
            "Please fill in all emergency contact details.",
            "danger"
        )

        return redirect(url_for("dashboard"))

    contact = {
        "name": name,
        "phone": phone,
        "relationship": relationship
    }

    emergency_contacts.append(contact)

    flash(
        "Emergency contact added successfully!",
        "success"
    )

    return redirect(url_for("dashboard"))


# =====================================
# CHECK-IN HISTORY
# =====================================

@app.route("/history")
def history():

    return render_template(
        "history.html",
        checkins=checkins
    )


# =====================================
# ADMIN DASHBOARD
# =====================================

@app.route("/admin")
def admin_dashboard():

    total_safe = len(checkins)

    regions = {}

    for checkin in checkins:

        region = checkin["region"]

        regions[region] = regions.get(region, 0) + 1

    return render_template(
        "admin.html",
        total_safe=total_safe,
        regions=regions
    )


# =====================================
# NEPAL EMERGENCY CONTACTS PAGE
# =====================================

@app.route("/emergency-contacts")
def emergency_contacts_page():

    return render_template(
        "emergency_contacts.html",
        services=emergency_services
    )


# =====================================
# RUN FLASK APPLICATION
# =====================================

if __name__ == "__main__":

    app.run(debug=True)
