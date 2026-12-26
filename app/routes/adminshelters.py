from app.controllers.adminshelterscontroller import (
    AdminShelterCapacityView,
    AdminShelterManagerView,
    AdminSheltersView,
)
from app.routes.base import RouteGroup


class AdminSheltersRoutes(RouteGroup):
    name = "admin_shelters"
    url_prefix = "/admin/shelters"

    routes = (
        ("/", AdminSheltersView, "index", {"strict_slashes": False}),
        (
            "/<int:shelter_id>/capacity",
            AdminShelterCapacityView,
            "capacity",
        ),
        (
            "/<int:shelter_id>/manager",
            AdminShelterManagerView,
            "manager",
        ),
    )


admin_shelters_bp = AdminSheltersRoutes(__name__).blueprint
