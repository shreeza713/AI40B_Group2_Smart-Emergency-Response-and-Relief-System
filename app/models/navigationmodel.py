"""Road network and blocked-road data for safe route navigation.

The road network is kept in memory so the map page works without extra
database tables. Blocked roads reported from the map page stay active for
the running server until the user resets them.
"""

# Kathmandu Valley safe points with real GPS coordinates for OpenStreetMap.
_NODES = [
    {
        "node_id": 1,
        "name": "Kathmandu Durbar Square",
        "area": "Central Kathmandu",
        "lat": 27.7043,
        "lng": 85.3069,
    },
    {
        "node_id": 2,
        "name": "Thamel Chowk",
        "area": "Thamel",
        "lat": 27.7154,
        "lng": 85.3123,
    },
    {
        "node_id": 3,
        "name": "Ratna Park",
        "area": "Central Kathmandu",
        "lat": 27.7037,
        "lng": 85.3173,
    },
    {
        "node_id": 4,
        "name": "New Baneshwor",
        "area": "Baneshwor",
        "lat": 27.6895,
        "lng": 85.3433,
    },
    {
        "node_id": 5,
        "name": "Patan Durbar Square",
        "area": "Lalitpur",
        "lat": 27.6727,
        "lng": 85.3250,
    },
    {
        "node_id": 6,
        "name": "Jawalakhel",
        "area": "Lalitpur",
        "lat": 27.6744,
        "lng": 85.3120,
    },
    {
        "node_id": 7,
        "name": "Koteshwor",
        "area": "Koteshwor",
        "lat": 27.6786,
        "lng": 85.3491,
    },
    {
        "node_id": 8,
        "name": "Gongabu Bus Park",
        "area": "Gongabu",
        "lat": 27.7360,
        "lng": 85.3100,
    },
    {
        "node_id": 9,
        "name": "Chabahil",
        "area": "Chabahil",
        "lat": 27.7172,
        "lng": 85.3450,
    },
    {
        "node_id": 10,
        "name": "Kalanki",
        "area": "Kalanki",
        "lat": 27.6932,
        "lng": 85.2811,
    },
    {
        "node_id": 11,
        "name": "Tripureshwor",
        "area": "Central Kathmandu",
        "lat": 27.6939,
        "lng": 85.3145,
    },
    {
        "node_id": 12,
        "name": "Bhaktapur Durbar Square",
        "area": "Bhaktapur",
        "lat": 27.6710,
        "lng": 85.4298,
    },
]

_SEGMENTS = [
    {
        "segment_id": 1,
        "road_name": "Durbar Square - Ratna Park",
        "from_node": 1,
        "to_node": 3,
        "distance_km": 1.3,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "fire_rescue",
    },
    {
        "segment_id": 2,
        "road_name": "Thamel - Durbar Square",
        "from_node": 2,
        "to_node": 1,
        "distance_km": 1.4,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "fire_rescue",
    },
    {
        "segment_id": 3,
        "road_name": "Thamel - Ratna Park",
        "from_node": 2,
        "to_node": 3,
        "distance_km": 1.6,
        "vehicle_allowed": True,
        "is_blocked": True,
        "hazard_reason": "Flood debris",
        "layer": "flood_watch",
    },
    {
        "segment_id": 4,
        "road_name": "Ratna Park - New Baneshwor",
        "from_node": 3,
        "to_node": 4,
        "distance_km": 3.0,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "medical",
    },
    {
        "segment_id": 5,
        "road_name": "Ratna Park - Tripureshwor",
        "from_node": 3,
        "to_node": 11,
        "distance_km": 1.2,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "medical",
    },
    {
        "segment_id": 6,
        "road_name": "Tripureshwor - Jawalakhel",
        "from_node": 11,
        "to_node": 6,
        "distance_km": 3.7,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "medical",
    },
    {
        "segment_id": 7,
        "road_name": "Tripureshwor - Patan Durbar Square",
        "from_node": 11,
        "to_node": 5,
        "distance_km": 2.8,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "flood_watch",
    },
    {
        "segment_id": 8,
        "road_name": "Patan Durbar Square - Jawalakhel",
        "from_node": 5,
        "to_node": 6,
        "distance_km": 1.7,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "medical",
    },
    {
        "segment_id": 9,
        "road_name": "New Baneshwor - Koteshwor",
        "from_node": 4,
        "to_node": 7,
        "distance_km": 3.1,
        "vehicle_allowed": True,
        "is_blocked": True,
        "hazard_reason": "Road collapse",
        "layer": "fire_rescue",
    },
    {
        "segment_id": 10,
        "road_name": "Ratna Park - Chabahil",
        "from_node": 3,
        "to_node": 9,
        "distance_km": 4.8,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "fire_rescue",
    },
    {
        "segment_id": 11,
        "road_name": "Gongabu - Chabahil",
        "from_node": 8,
        "to_node": 9,
        "distance_km": 4.2,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "flood_watch",
    },
    {
        "segment_id": 12,
        "road_name": "Gongabu - Kalanki",
        "from_node": 8,
        "to_node": 10,
        "distance_km": 3.6,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "flood_watch",
    },
    {
        "segment_id": 13,
        "road_name": "Kalanki - Tripureshwor",
        "from_node": 10,
        "to_node": 11,
        "distance_km": 4.0,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "medical",
    },
    {
        "segment_id": 14,
        "road_name": "New Baneshwor - Bhaktapur",
        "from_node": 4,
        "to_node": 12,
        "distance_km": 11.0,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "fire_rescue",
    },
    {
        "segment_id": 15,
        "road_name": "Koteshwor - Bhaktapur",
        "from_node": 7,
        "to_node": 12,
        "distance_km": 9.0,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "fire_rescue",
    },
    {
        "segment_id": 16,
        "road_name": "Chabahil - New Baneshwor",
        "from_node": 9,
        "to_node": 4,
        "distance_km": 6.5,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "medical",
    },
    {
        "segment_id": 17,
        "road_name": "Ratna Park - Gongabu",
        "from_node": 3,
        "to_node": 8,
        "distance_km": 5.2,
        "vehicle_allowed": True,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "fire_rescue",
    },
    {
        "segment_id": 18,
        "road_name": "Durbar Square - Patan (footpath)",
        "from_node": 1,
        "to_node": 5,
        "distance_km": 3.5,
        "vehicle_allowed": False,
        "is_blocked": False,
        "hazard_reason": None,
        "layer": "flood_watch",
    },
]


class RouteModel:
    """Provide map nodes, road segments, and blocked-road updates."""

    def fetch_all_nodes(self):
        return [dict(node) for node in _NODES]

    def fetch_all_segments(self):
        node_by_id = {node["node_id"]: node for node in _NODES}
        segments = []
        for segment in _SEGMENTS:
            start = node_by_id.get(segment["from_node"], {})
            end = node_by_id.get(segment["to_node"], {})
            record = dict(segment)
            record["lat1"] = start.get("lat")
            record["lng1"] = start.get("lng")
            record["lat2"] = end.get("lat")
            record["lng2"] = end.get("lng")
            segments.append(record)
        return segments

    def fetch_incidents(self, active_layers):
        """Return an empty list; live incidents come from the emergency report feed."""
        return []

    def report_road_hazard(self, segment_id, hazard_title, location_name):
        segment = next(
            (item for item in _SEGMENTS if item["segment_id"] == segment_id),
            None,
        )
        if not segment:
            return

        endpoints = {segment["from_node"], segment["to_node"]}
        for item in _SEGMENTS:
            if {item["from_node"], item["to_node"]} == endpoints:
                item["is_blocked"] = True
                item["hazard_reason"] = hazard_title or "Blocked Road"

    def reset_all_hazards(self):
        for item in _SEGMENTS:
            item["is_blocked"] = False
            item["hazard_reason"] = None
