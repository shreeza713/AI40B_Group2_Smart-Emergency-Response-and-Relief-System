import json, os
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, url_for

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret")
DATA_FILE = Path(os.getenv("DATA_FILE", "responza_data.json"))
MAX_CONTACTS = 5

def load_data():
    if not DATA_FILE.exists():
        return {"contacts": [], "notifications_enabled": True, "logs": []}
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        data.setdefault("contacts", [])
        data.setdefault("notifications_enabled", True)
        data.setdefault("logs", [])
        return data
    except (json.JSONDecodeError, OSError):
        return {"contacts": [], "notifications_enabled": True, "logs": []}

def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def timestamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

def log_event(name, channel, status, detail=""):
    data = load_data()
    data["logs"].insert(0, {
        "contact_name": name, "channel": channel, "status": status,
        "detail": detail[:250], "time": timestamp()
    })
    data["logs"] = data["logs"][:30]
    save_data(data)

def valid_phone(phone):
    value = phone.strip().replace(" ", "").replace("-", "")
    return value.startswith("+") and value[1:].isdigit() and 8 <= len(value) <= 15

def send_contact_alert(contact, message):
    sid, token = os.getenv("TWILIO_ACCOUNT_SID", ""), os.getenv("TWILIO_AUTH_TOKEN", "")
    sms_from, wa_from = os.getenv("TWILIO_SMS_FROM", ""), os.getenv("TWILIO_WHATSAPP_FROM", "")
    if not sid or not token:
        log_event(contact["name"], "SMS", "NOT CONFIGURED", "Set Twilio credentials in .env")
        log_event(contact["name"], "WhatsApp", "NOT CONFIGURED", "Set Twilio credentials in .env")
        return
    try:
        from twilio.rest import Client
        client = Client(sid, token)
    except Exception as exc:
        log_event(contact["name"], "Provider", "FAILED", str(exc))
        return
    if sms_from:
        try:
            result = client.messages.create(body=message, from_=sms_from, to=contact["phone"])
            log_event(contact["name"], "SMS", "SUBMITTED", "Twilio SID: " + result.sid)
        except Exception as exc:
            log_event(contact["name"], "SMS", "FAILED", str(exc))
    else:
        log_event(contact["name"], "SMS", "NOT CONFIGURED", "TWILIO_SMS_FROM is empty")
    if wa_from:
        try:
            sender = wa_from if wa_from.startswith("whatsapp:") else "whatsapp:" + wa_from
            recipient = contact["phone"] if contact["phone"].startswith("whatsapp:") else "whatsapp:" + contact["phone"]
            result = client.messages.create(body=message, from_=sender, to=recipient)
            log_event(contact["name"], "WhatsApp", "SUBMITTED", "Twilio SID: " + result.sid)
        except Exception as exc:
            log_event(contact["name"], "WhatsApp", "FAILED", str(exc))
    else:
        log_event(contact["name"], "WhatsApp", "NOT CONFIGURED", "TWILIO_WHATSAPP_FROM is empty")

@app.route("/")
def dashboard():
    data = load_data()
    contacts = sorted(data["contacts"], key=lambda item: item["priority"])
    return render_template("dashboard.html", contacts=contacts, logs=data["logs"][:8],
                           enabled=data["notifications_enabled"], onboarding=(len(contacts) == 0),
                           max_contacts=MAX_CONTACTS, total_alerts=len(data["logs"]))

@app.post("/contacts/add")
def add_contact():
    data = load_data()
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip().replace(" ", "").replace("-", "")
    if not name or len(name) > 100 or not valid_phone(phone):
        flash("Enter a name and valid international phone number, e.g. +97798XXXXXXXX.", "error")
    elif len(data["contacts"]) >= MAX_CONTACTS:
        flash("You can save a maximum of five contacts.", "error")
    else:
        new_id = max([c["id"] for c in data["contacts"]] or [0]) + 1
        data["contacts"].append({"id": new_id, "name": name, "phone": phone,
                                 "priority": len(data["contacts"]) + 1})
        save_data(data)
        flash("Emergency contact added.", "success")
    return redirect(url_for("dashboard") + "#contacts")

@app.route("/contacts/<int:cid>/edit", methods=["GET", "POST"])
def edit_contact(cid):
    data = load_data()
    contact = next((c for c in data["contacts"] if c["id"] == cid), None)
    if contact is None:
        abort(404)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip().replace(" ", "").replace("-", "")
        if not name or len(name) > 100 or not valid_phone(phone):
            flash("Enter a valid name and international phone number.", "error")
        else:
            contact.update(name=name, phone=phone)
            save_data(data)
            flash("Contact updated.", "success")
            return redirect(url_for("dashboard") + "#contacts")
    return render_template("edit_contact.html", contact=contact)

@app.post("/contacts/<int:cid>/delete")
def delete_contact(cid):
    data = load_data()
    data["contacts"] = [c for c in data["contacts"] if c["id"] != cid]
    for index, contact in enumerate(sorted(data["contacts"], key=lambda x: x["priority"]), 1):
        contact["priority"] = index
    save_data(data)
    flash("Contact removed.", "success")
    return redirect(url_for("dashboard") + "#contacts")

@app.post("/contacts/<int:cid>/move/<direction>")
def move_contact(cid, direction):
    if direction not in ("up", "down"):
        abort(400)
    data = load_data()
    contacts = sorted(data["contacts"], key=lambda c: c["priority"])
    index = next((i for i, c in enumerate(contacts) if c["id"] == cid), None)
    if index is None:
        abort(404)
    swap = index - 1 if direction == "up" else index + 1
    if 0 <= swap < len(contacts):
        contacts[index]["priority"], contacts[swap]["priority"] = contacts[swap]["priority"], contacts[index]["priority"]
    data["contacts"] = contacts
    save_data(data)
    return redirect(url_for("dashboard") + "#contacts")

@app.post("/settings/notifications")
def notifications():
    data = load_data()
    data["notifications_enabled"] = request.form.get("enabled") == "yes"
    save_data(data)
    flash("Automatic notifications " + ("enabled." if data["notifications_enabled"] else "disabled."), "success")
    return redirect(url_for("dashboard") + "#settings")

@app.post("/sos")
def sos():
    data = load_data()
    contacts = sorted(data["contacts"], key=lambda c: c["priority"])
    if not contacts:
        flash("Add at least one emergency contact before using SOS.", "error")
        return redirect(url_for("dashboard") + "#contacts")
    if not data["notifications_enabled"]:
        flash("Automatic notifications are OFF. Enable them before triggering SOS.", "error")
        return redirect(url_for("dashboard") + "#settings")
    location = request.form.get("location", "").strip()
    details = request.form.get("details", "").strip()
    if not location:
        flash("Enter your current location or a map link.", "error")
        return redirect(url_for("dashboard") + "#sos")
    message = "EMERGENCY SOS! I need help. Location: " + location
    if details:
        message += " Details: " + details[:250]
    for contact in contacts:
        send_contact_alert(contact, message)
    flash("SOS notification attempts processed in contact priority order. See activity for provider status.", "success")
    return redirect(url_for("dashboard") + "#activity")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
