from models.navigationmodel import NavigationModel


class NavigationController:
    @staticmethod
    def build_navigation_context(args):
        locations = NavigationModel.fetch_locations()

        default_start = locations[0]["id"] if locations else 1
        default_end = locations[1]["id"] if len(locations) > 1 else default_start

        start_id = args.get("start_id", default=default_start, type=int)
        end_id = args.get("end_id", default=default_end, type=int)
        mode = args.get("mode", default="vehicle", type=str)

        if mode not in ("walking", "vehicle"):
            mode = "vehicle"

        start_location = NavigationModel.fetch_location_by_id(start_id)
        end_location = NavigationModel.fetch_location_by_id(end_id)

        safe_route = NavigationModel.fetch_safe_route(start_id, end_id)
        blocked_routes = NavigationModel.fetch_blocked_routes(start_id, end_id)

        eta_minutes = None
        if safe_route:
            eta_minutes = (
                safe_route["walking_mins"]
                if mode == "walking"
                else safe_route["vehicle_mins"]
            )

        return {
            "page_title": "Live map",
            "locations": locations,
            "start_id": start_id,
            "end_id": end_id,
            "start_location": start_location,
            "end_location": end_location,
            "travel_mode": mode,
            "safe_route": safe_route,
            "blocked_routes": blocked_routes,
            "blocked_count": len(blocked_routes),
            "eta_minutes": eta_minutes,
        }