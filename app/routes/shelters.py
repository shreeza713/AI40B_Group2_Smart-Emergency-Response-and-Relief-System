from app.controllers.sheltercontroller import (
    ShelterAvailabilityApiView,
    ShelterManagerView,
    ShelterOccupantAddView,
    ShelterOccupantLeaveView,
    SheltersView,
)
from app.routes.base import RouteGroup


class ShelterRoutes(RouteGroup):
    name = "shelters"
    url_prefix = "/shelters"

    routes = (
        ("/", SheltersView, "index", {"strict_slashes": False}),
        ("/manage", ShelterManagerView, "manage"),
        ("/manage/occupants", ShelterOccupantAddView, "add_occupant"),
        (
            "/manage/occupants/<int:occupant_id>/leave",
            ShelterOccupantLeaveView,
            "remove_occupant",
        ),
        ("/availability", ShelterAvailabilityApiView, "availability"),
    )


shelters_bp = ShelterRoutes(__name__).blueprint
