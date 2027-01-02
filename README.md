# ResponZa — Smart Emergency Response & Relief System

A Flask + Jinja2 web app for reporting emergencies, viewing incidents and alerts, tracking requests, managing trusted contacts, and registering as a volunteer. Admins manage users, responders, shelters, reports, and announcements.

## Tech stack
- Python 3, Flask, Flask-WTF
- MySQL (via PyMySQL)
- Jinja2 templates, HTML, CSS, JavaScript
- Optional: Twilio (SMS), Brevo (email)

## Prerequisites
- Python 3.10 or newer
- MySQL server running locally
- A MySQL database named `responza_db` (or set `DB_NAME` in `.env`)

## Setup
1. Create and activate a virtual environment.
   - Windows (PowerShell): `python -m venv venv` then `.\venv\Scripts\Activate.ps1`
   - Linux/macOS: `python3 -m venv venv` then `source venv/bin/activate`
2. Install packages: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in `DB_USER`, `DB_PASSWORD`, and any optional keys.
4. Create the database: `CREATE DATABASE responza_db;` in MySQL.
5. Run the app: `python run.py`
6. Open `http://127.0.0.1:5000` in a browser.

The app creates its tables on first startup. The configured database user needs permission to create tables.

## Default admin login
- Email: `adminresponza@gmail.com`
- Password: `Admin@123`
Change these in `.env` via `ADMIN_EMAIL` and `ADMIN_PASSWORD`.

## Environment variables
See `.env.example`. Key ones:
- `SECRET_KEY` - Flask secret key.
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` - MySQL connection.
- `ADMIN_EMAIL`, `ADMIN_PASSWORD` - Predefined admin account.
- `EMERGENCY_SMS_NUMBER` - SMS reporting number (default `100`).
- `TWILIO_*` - Optional SMS/WhatsApp.
- `BREVO_*` - Email for OTP and password reset.
- `DUPLICATE_REPORT_WINDOW_MINUTES`, `DUPLICATE_REPORT_DISTANCE_KM` - Duplicate report detection.

## Main features
- Report emergencies, SOS, and request help.
- View incidents, alerts, and a risk map.
- Track an emergency request status.
- Trusted emergency contacts API (CRUD, CSRF protected).
- Volunteer registration and responder recommendations.
- Shelters, inventory, donations, feedback.
- First-aid and preparedness guides.
- Community hazard reporting.
- Notifications and notification preferences.
- Security and data privacy (consent, deletion requests).
- Multi-language (English/Nepali) and theme preferences.
- Admin panel: users, reports, responders, shelters, messages, announcements, settings, metrics.

## Trusted contacts API
Authenticated users can manage their own contacts:
- `GET /api/trusted-contacts`
- `POST /api/trusted-contacts` with JSON `name`, `phone`, `relationship`
- `PUT /api/trusted-contacts/<contact_id>`
- `DELETE /api/trusted-contacts/<contact_id>`
Mutations need a valid Flask-WTF CSRF token in the `X-CSRFToken` header. The API ignores any user ID from the request.

## Folder map
```
AI40B_Group2_Smart-Emergency-Response-and-Relief-System/
├── run.py                     # Start the app
├── config.py                  # App and MySQL settings
├── requirements.txt           # Python packages
├── .env.example               # Template for secrets
├── create_admin.py            # Creates admin account
├── migrate_db.py              # Applies DB migrations
├── seed_test_data.py          # Seeds sample data
├── test_db.py                 # DB connectivity check
│
├── app/
│   ├── __init__.py            # Creates Flask app, registers blueprints
│   ├── controllers/           # Page logic (class-based views)
│   ├── models/                # Data classes (raw SQL / files, no ORM)
│   ├── routes/                # Route paths only (no logic)
│   ├── templates/             # Jinja2 HTML pages
│   │   ├── components/        # Reusable HTML pieces
│   │   ├── account/           # Profile, settings, notifications
│   │   └── accessibility/     # Accessibility page
│   ├── static/                # CSS, JS, images, uploads
│   └── utils/                 # Helpers (DB, email, OTP, i18n, etc.)
│
├── migrations/                # SQL migration files
├── database/                  # Database setup SQL
└── tests/                     # Automated tests (pytest)
```

### `app/controllers/`
Page logic. Each file covers one feature area (auth, dashboard, report, map, incidents, alerts, admin, security, tracking, etc.).

### `app/models/`
Data access using raw SQL. Includes users, reports, tracking, notifications, shelters, donations, roles, hazards, volunteers, trusted contacts, and more.

### `app/routes/`
Defines URL paths and blueprints. No business logic. `base.py` provides the shared `RouteGroup` class.

### `app/utils/`
Helpers for database access, email, OTP, translations, heatmaps, safety data, SOS data, pathfinding, and PDF generation.

### `app/templates/`
One HTML file per page, plus `base.html` layout and reusable components in `components/`.

## Running tests
```
pytest
```
Tests live in `tests/` and use the app's test configuration.

## Notes
- Do not commit `.env` or real passwords.
- Notifications for emergency contacts are recorded in the inbox; SMS/push is not sent by this app.
- The app uses the configured user ID for some demo features; connect to authenticated user IDs when enabling full auth.