"""Routes for the trusted emergency contacts API."""

from app.controllers.trustedcontactscontroller import (
    TrustedContactItemView,
    TrustedContactsCollectionView,
)
from app.routes.base import RouteGroup


class TrustedContactsRoutes(RouteGroup):
    name = "trusted_contacts"
    routes = (
        ("/api/trusted-contacts", TrustedContactsCollectionView, "collection"),
        (
            "/api/trusted-contacts/<int:contact_id>",
            TrustedContactItemView,
            "item",
        ),
    )


trusted_contacts_bp = TrustedContactsRoutes(__name__).blueprint
