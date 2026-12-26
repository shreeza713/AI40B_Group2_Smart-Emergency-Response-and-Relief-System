from flask import render_template, request, redirect, url_for
from app.models.navigationmodel import RouteModel
from app.utils.navigation import Pathfinder


class MapController:
    def __init__(self, model=None, pathfinder=None):
        self.model = model or RouteModel()
        self.pathfinder = pathfinder or Pathfinder()

    def render_live_map(self):
        start_id = request.args.get("start", default=1, type=int)
        end_id = request.args.get("end", default=6, type=int)
        mode = request.args.get("mode", default="vehicle", type=str)

        if "filter_submitted" in request.args:
            active_layers = request.args.getlist("layers")
        else:
            active_layers = ["fire_rescue", "medical", "flood_watch"]

        nodes = self.model.fetch_all_nodes()
        segments = self.model.fetch_all_segments()
        incidents = self.model.fetch_incidents(active_layers)
        route_result = self.pathfinder.calculate_safe_route(nodes, segments, start_id, end_id, mode)

        seen_roads = set()
        unique_roads = []
        for s in segments:
            if s["road_name"] not in seen_roads and not s["is_blocked"]:
                seen_roads.add(s["road_name"])
                unique_roads.append(s)

        responders = [
            {"x": 445, "y": 145, "status": "unit"},
            {"x": 165, "y": 315, "status": "available"}
        ]

        return render_template(
            "live_map.html",
            nodes=nodes,
            segments=segments,
            incidents=incidents,
            responders=responders,
            route=route_result,
            start_id=start_id,
            end_id=end_id,
            mode=mode,
            active_layers=active_layers,
            unique_roads=unique_roads
        )

    def handle_report_hazard(self):
        segment_id = request.form.get("segment_id", type=int)
        hazard_title = request.form.get("hazard_title", default="Blocked Road")
        location_name = request.form.get("location_name", default="Kathmandu Valley")

        start_id = request.form.get("start", default=1, type=int)
        end_id = request.form.get("end", default=6, type=int)
        mode = request.form.get("mode", default="vehicle", type=str)

        if segment_id:
            self.model.report_road_hazard(segment_id, hazard_title, location_name)

        return redirect(url_for("map_bp.live_map", start=start_id, end=end_id, mode=mode))

    def handle_reset_hazards(self):
        start_id = request.form.get("start", default=1, type=int)
        end_id = request.form.get("end", default=6, type=int)
        mode = request.form.get("mode", default="vehicle", type=str)

        self.model.reset_all_hazards()
        return redirect(url_for("map_bp.live_map", start=start_id, end=end_id, mode=mode))