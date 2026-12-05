from flask import Blueprint, render_template

PAGES = [
    ("dashboard", "Dashboard", "/dashboard"),
    ("map", "Map", "/map"),
    ("alerts", "Alerts", "/alerts"),
    ("admin", "Admin", "/admin"),
    ("security", "Security", "/security"),
]


def _make_blueprint(name, label, url):
    bp = Blueprint(name, __name__, url_prefix=url)

    def index():
        return render_template("placeholder.html", active_nav=name, page_label=label)

    bp.add_url_rule("/", endpoint="index", view_func=index, strict_slashes=False)
    return bp


PLACEHOLDER_BLUEPRINTS = [_make_blueprint(*page) for page in PAGES]
