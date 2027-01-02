import pytest

from app.controllers.mapcontroller import (
    SEARCH_RADIUS_METERS,
    _find_nearest_services,
)


@pytest.fixture
def hospital_elements():
    return [
        {
            "lat": 27.72,
            "lon": 85.32,
            "tags": {"amenity": "hospital", "name": "Closed nearby", "closed": "yes"},
        },
        {
            "lat": 27.73,
            "lon": 85.32,
            "tags": {
                "amenity": "hospital",
                "name": "Nearest active",
                "opening_hours": "24/7",
            },
        },
        {
            "lat": 27.80,
            "lon": 85.32,
            "tags": {"amenity": "hospital", "name": "Too far"},
        },
    ]


def test_nearby_search_uses_a_five_kilometer_radius(hospital_elements):
    services = _find_nearest_services(27.71, 85.32, hospital_elements)

    assert SEARCH_RADIUS_METERS == 5000
    assert services["hospital"][0]["name"] == "Nearest active"


def test_nearby_search_omits_facilities_beyond_five_kilometers():
    elements = [
        {
            "lat": 27.77,
            "lon": 85.32,
            "tags": {"amenity": "hospital", "name": "Too far"},
        },
    ]

    services = _find_nearest_services(27.71, 85.32, elements)

    assert services["hospital"] == []


@pytest.mark.parametrize(
    "closed_tags",
    [
        {"disused": "yes"},
        {"operational_status": "closed"},
        {"disused:amenity": "hospital"},
        {"opening_hours": "Mo-Su off"},
    ],
)
def test_nearest_search_skips_explicitly_closed_facilities(closed_tags):
    elements = [
        {
            "lat": 27.711,
            "lon": 85.32,
            "tags": {"amenity": "hospital", "name": "Closed", **closed_tags},
        },
        {
            "lat": 27.712,
            "lon": 85.32,
            "tags": {"amenity": "hospital", "name": "Open candidate"},
        },
    ]

    services = _find_nearest_services(27.71, 85.32, elements)

    assert services["hospital"][0]["name"] == "Open candidate"


def test_nearest_search_returns_no_facility_if_all_are_explicitly_closed():
    elements = [
        {
            "lat": 27.711,
            "lon": 85.32,
            "tags": {"amenity": "police", "name": "Closed station", "closed": "yes"},
        },
    ]

    services = _find_nearest_services(27.71, 85.32, elements)

    assert services["police"] == []


def test_hospitals_and_clinics_are_returned_as_distinct_sorted_options():
    elements = [
        {
            "lat": 27.712,
            "lon": 85.32,
            "tags": {"amenity": "hospital", "name": "City Hospital"},
        },
        {
            "lat": 27.711,
            "lon": 85.32,
            "tags": {"healthcare": "clinic", "name": "Community Clinic"},
        },
        {
            "lat": 27.713,
            "lon": 85.32,
            "tags": {"amenity": "clinic", "name": "Walk-in Clinic"},
        },
    ]

    services = _find_nearest_services(27.71, 85.32, elements)

    assert [option["name"] for option in services["hospital"]] == ["City Hospital"]
    assert [option["name"] for option in services["clinic"]] == [
        "Community Clinic",
        "Walk-in Clinic",
    ]


def test_nearest_search_returns_up_to_five_options_in_distance_order():
    elements = [
        {
            "lat": 27.71 + offset / 111_320,
            "lon": 85.32,
            "tags": {"amenity": "clinic", "name": f"Clinic {offset}"},
        }
        for offset in (400, 100, 300, 200, 500, 600)
    ]

    services = _find_nearest_services(27.71, 85.32, elements)

    assert [option["name"] for option in services["clinic"]] == [
        "Clinic 100",
        "Clinic 200",
        "Clinic 300",
        "Clinic 400",
        "Clinic 500",
    ]