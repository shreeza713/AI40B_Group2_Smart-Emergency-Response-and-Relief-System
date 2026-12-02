# ResponZa — Smart Emergency Response & Relief System

A clean, student-friendly **Flask + Jinja2** project template organized like Next.js (`src/` folder with 1-to-1 routes, templates, components, and static assets).

---

## Folder Map (Where Everything Lives)

```text
AI40B_Group2_Smart-Emergency-Response-and-Relief-System/
├── app.py                     # Start the app: `python app.py`
├── config.py                  # App & MySQL settings
├── requirements.txt           # Python packages to install
├── .env.example               # Copy to `.env` for local secrets
│
├── src/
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
│       └── security_data.py   # Data & logic for Security page
│
└── tests/                     # Automated tests (`pytest`)
    ├── conftest.py
    └── test_routes.py
```

### Quick Cheat Sheet: "Which file do I edit?"

| If you want to change... | Edit this file |
|---|---|
| **Backend logic / URL** for a page | `src/routes/<page>.py` |
| **HTML** for a page | `src/templates/<page>.html` |
| **Sidebar / Topbar** (shared on all pages) | `src/templates/components/sidebar.html` or `topbar.html` |
| **Colors, layout, or CSS** | `src/static/css/style.css` |
| **JavaScript** | `src/static/js/script.js` |
| **MySQL database connection** | `src/utils/db.py` + `.env` |

### How to Add a New Page (3 Easy Steps)

1. Create `src/templates/mypage.html` (copy `src/templates/report.html` as a starter).
2. Create `src/routes/mypage.py` with a Blueprint and `@mypage_bp.route("/")`.
3. Add `mypage_bp` to `ALL_BLUEPRINTS` in `src/routes/__init__.py`.

---

## How to Run Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Create your .env file
cp .env.example .env

# 3. Run the server
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## How to Run Tests

```bash
pytest
```

---

## Beginner Team Workflow (Pull → Edit → Test → Push)

Because everyone works in their own file (`src/routes/<feature>.py` and `src/templates/<feature>.html`), you will **avoid merge conflicts** if you follow these 4 steps every time:

1. **Pull the latest code before you start:**
   ```bash
   git pull origin main
   ```
2. **Edit only your assigned page files** (for example `src/routes/map.py` and `src/templates/map.html`).
3. **Test and run locally before pushing:**
   ```bash
   python -m pytest -v
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser and check your page.
4. **Save and push your work:**
   ```bash
   git add .
   git commit -m "Update <your feature name>"
   git push
   ```

## Deploying

This project exposes the WSGI `app` object directly in `app.py`, so it is ready to deploy on Render, Railway, or PythonAnywhere:
- **Start command:** `python app.py` (local) or `gunicorn app:app` (production).
- **Environment variables:** Set `SECRET_KEY` and `FLASK_DEBUG=false` (plus `DB_*` if using MySQL).
