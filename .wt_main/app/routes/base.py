"""Shared class that turns declared route paths into a Flask blueprint."""

from flask import Blueprint


class RouteGroup:
    """Base class for route modules.

    Subclasses declare ``name``, ``url_prefix`` and ``routes``, where each
    route is ``(path, view_class, endpoint)`` or
    ``(path, view_class, endpoint, options)``.
    """

    name = ""
    url_prefix = None
    routes = ()

    def __init__(self, import_name):
        self.blueprint = Blueprint(
            self.name, import_name, url_prefix=self.url_prefix
        )
        views = {}
        for rule in self.routes:
            path, view, endpoint = rule[0], rule[1], rule[2]
            options = rule[3] if len(rule) > 3 else {}
            view_func = views.setdefault(endpoint, view.as_view(endpoint))
            self.blueprint.add_url_rule(path, view_func=view_func, **options)
