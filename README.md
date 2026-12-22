# ResponZa — Smart Emergency Response & Relief System

A clean, student-friendly **Flask + Jinja2** project template organized with 1-to-1 routes, templates, components, and static assets under `app/`.

---

## Local database configuration

Copy `.env.example` to `.env` and set `DB_USER` and `DB_PASSWORD` to credentials
that are valid for your local MySQL server. The configured database (`DB_NAME`)
must exist, and the account needs permission to create the notifications,
trusted emergency contacts, and volunteer profile tables on first startup. Do
not put real passwords in `.env.example` or commit `.env`.

## Volunteer registration

Signed-in non-admin users can open **Volunteer registration** from the profile
menu at `/account/volunteer-registration`. They can save multiple skills,
current availability, a service area, and optional coordinates. The app creates
the supporting tables on startup; the SQL migration is
`migrations/005_create_volunteer_profiles.sql`.

The admin-only responder recommendations at `/responders/` use verified
volunteer registrations, matching currently available volunteers by skill.
Volunteers without coordinates remain eligible and are ranked after those with
known distance. Equipment is not matched because it is not collected by the
registration form.

## Trusted emergency contacts API

The authenticated-user API supports:

- `GET /api/trusted-contacts` to list the signed-in user's contacts.
- `POST /api/trusted-contacts` with JSON fields `name`, `phone`, and
  `relationship` to create a contact.
- `PUT /api/trusted-contacts/<contact_id>` with the same JSON fields to update.
- `DELETE /api/trusted-contacts/<contact_id>` to remove a contact.

All operations are restricted to the verified regular user in the session.
Mutation requests require a valid Flask-WTF CSRF token in the `X-CSRFToken`
header. The API does not accept a user ID from the request.
must exist, and the account needs permission to create the notifications table
on first startup. Do not put real passwords in `.env.example` or commit `.env`.

---

## Notification persistence

The in-app notification inbox stores official alerts, safety check-in records,
and emergency tracking updates in MySQL. App startup creates the notification
table if it does not exist, so the configured database user needs
table-creation permission. The current demo uses the
application’s configured user ID; connect this to authenticated user IDs when
authentication is enabled.

Notifications created for emergency contacts are recorded in the inbox; this
does not send SMS or push messages.

---

## Folder Map (Where Everything Lives)

```text
AI40B_Group2_Smart-Emergency-Response-and-Relief-System/
├── run.py                     # Start the app: `python run.py`
├── config.py                  # App & MySQL settings
├── requirements.txt           # Python packages to install
├── .env.example               # Copy to `.env` for local secrets
│
├── app/
│   ├── __init__.py            # Creates the Flask app & connects routes/templates/static
│   │
│   ├── controllers/           # Class-based controllers (page logic)
│   │   ├── __init__.py        # Exports every controller class
│   │   ├── authcontroller.py  # LoginView, RegisterView
│   │   ├── dashboardcontroller.py
│   │   ├── reportcontroller.py
│   │   ├── mapcontroller.py
│   │   ├── incidentscontroller.py
│   │   ├── alertscontroller.py
│   │   ├── admincontroller.py
│   │   ├── securitycontroller.py
│   │   └── trackingcontroller.py
│   │
│   ├── models/                # Data classes (raw SQL / files, no ORM)
│   │   ├── __init__.py
│   │   ├── database.py        # Database class: PyMySQL raw SQL helper
│   │   ├── usermodel.py       # UserModel: raw SQL user queries
│   │   ├── reportmodel.py     # ReportModel: JSON report storage
│   │   └── trackingmodel.py   # TrackingModel: emergency request store
│   │
│   ├── routes/                # Route paths only (no logic)
│   │   ├── __init__.py        # Lists all route files in ALL_BLUEPRINTS
│   │   ├── dashboard.py       # / and /dashboard
│   │   ├── report.py          # /report
│   │   ├── map.py             # /map
│   │   ├── incidents.py       # /incidents
│   │   ├── alerts.py          # /alerts
│   │   ├── admin.py           # /admin
│   │   └── security.py        # /security (Story 1.2)
│   │
│   ├── templates/             # Jinja2 HTML pages (1 file per page)
│   │   ├── base.html          # Main layout (sidebar + topbar + page content)
│   │        # Reusable HTML pieces (like React/Next components)
│   │   │   ├── sidebar.html
│   │   │   ├── topbar.html
│   │   │   └── flash_messages.html
│   │   ├── dashboard.html
│   │   ├── report.html
│   │   ├── map.html
│   │   ├── incidents.html
│   │   ├── alerts.html
│   │   ├── admin.html
│   │   ├── security.html
│   │   ├── 404.html
│   │   └── 500.html
│   │
│   ├── static/                # CSS, JavaScript, and images
│   │   ├── css/style.css
│   │   ├── js/script.js
│   │   └── images/
│   │
│   └── utils/                 # Helper classes
│       ├── heatmap.py         # Heatmap class for the Alerts / Risk Map page
│       ├── incidents_data.py  # IncidentsData class for the incident pages
│       ├── safety_data.py     # SafetyData class for check-ins and contacts
│       ├── security_data.py   # SecurityData class for the Security page
│       └── sos_data.py        # SosData class for SOS alerts
│
└── tests/                     # Automated tests (`pytest`)
   ├── conftest.py
   └── test_routes.py