# ResponZa — Smart Emergency Response & Relief System

A clean, student-friendly **Flask + Jinja2** project template organized with 1-to-1 routes, templates, components, and static assets under `app/`.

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
│   ├── routes/                # Python backend routes (1 file per page)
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
│   │   ├── components/        # Reusable HTML pieces (like React/Next components)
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
│   └── utils/                 # Helper Python files
│       ├── db.py              # MySQL connection helper (PyMySQL)
│       ├── heatmap.py         # Data & logic for Alerts / Risk Map page
│       └── security_data.py   # Data & logic for Security page
│
└── tests/                     # Automated tests (`pytest`)
   ├── conftest.py
   └── test_routes.py