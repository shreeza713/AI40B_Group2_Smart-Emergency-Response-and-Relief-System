from flask import Blueprint

from app.controllers.pagecontroller import PageController


class PageRoutes:
    PAGES = [
        ("dashboard", "Dashboard", "/dashboard"),
        ("map", "Map", "/map"),
        ("alerts", "Alerts", "/alerts"),
        ("security", "Security", "/security"),
    ]

    def __init__(self):
        self.controller = PageController()

    def register(self):
        blueprints = []
        for name, label, url in self.PAGES:
            blueprint = Blueprint(name, __name__, url_prefix=url)
            blueprint.route("/", endpoint="index", strict_slashes=False)(
                self._make_view(name, label)
            )
            blueprints.append(blueprint)
        return blueprints

    def _make_view(self, name, label):
        controller = self.controller

        def view():
            return controller.placeholder(name, label)

        view.__name__ = f"{name}_index"
        return view
