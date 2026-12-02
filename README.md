# ResponZa — Smart Emergency Response and Relief System

A modular **Flask + Jinja2** web application template structured for team development (`AI40B_Group2_Smart-Emergency-Response-and-Relief-System`).

## Project Structure

```text
AI40B_Group2_Smart-Emergency-Response-and-Relief-System/
├── .env.example              # Environment variable template
├── .gitignore                # Git ignore rules
├── README.md                 # Project documentation
├── requirements.txt          # Python dependencies
├── run.py                    # Application entrypoint
├── app/
│   ├── __init__.py           # Application factory (create_app), context processor, error handlers
│   ├── config.py             # Environment configs (Development, Testing, Production)
│   ├── extensions.py         # Flask extensions (CSRFProtect)
│   ├── routes/               # Modular Flask Blueprints
│   │   ├── __init__.py
│   │   ├── main.py           # Core workspace routes (/, /dashboard, /report, /map, /incidents, /alerts, /admin)
│   │   └── security.py       # Story 1.2 Security & privacy routes (/security/*)
│   ├── services/             # Business logic & data access layer
│   │   ├── __init__.py
│   │   └── security_service.py
│   ├── static/
│   │   ├── css/main.css      # Global stylesheet
│   │   ├── js/main.js        # Client-side enhancements
│   │   └── img/.gitkeep      # Static images folder
│   └── templates/
│       ├── base.html         # Base Jinja2 layout
│       ├── partials/         # Reusable template fragments (_sidebar, _topbar, _flashes)
│       ├── pages/            # Page templates extending base.html
│       └── errors/           # Custom 404 and 500 templates
└── tests/
    ├── __init__.py
    ├── conftest.py           # Pytest fixtures
    └── test_routes.py        # Route & workflow tests
```

## Quick Start

1. **Create and activate a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```

4. **Run the development server**:
   ```bash
   python run.py
   ```
   Or using the Flask CLI:
   ```bash
   flask --app run run --debug
   ```
   Open `http://127.0.0.1:5000` in your browser.

## Running Tests

```bash
pytest
```
