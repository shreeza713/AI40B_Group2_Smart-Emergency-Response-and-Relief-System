"""Shortest safe-route pathfinder that avoids blocked road segments."""

import heapq


class Pathfinder:
    def __init__(self, speeds_kmh=None):
        self.speeds_kmh = speeds_kmh or {
            "walking": 4.8,
            "vehicle": 32.0,
        }

    def calculate_safe_route(self, nodes, segments, start_id, end_id, mode="vehicle"):
        node_map = {node["node_id"]: node for node in nodes}
        graph = {node["node_id"]: [] for node in nodes}

        if start_id not in node_map or end_id not in node_map:
            return {
                "found": False,
                "nodes": [],
                "segments": [],
                "total_distance_km": 0,
                "eta_minutes": None,
                "mode": mode,
            }

        for segment in segments:
            if segment.get("is_blocked"):
                continue
            if mode == "vehicle" and not segment.get("vehicle_allowed", True):
                continue

            from_node = segment["from_node"]
            to_node = segment["to_node"]
            if from_node not in node_map or to_node not in node_map:
                continue

            distance = float(segment["distance_km"])
            # Roads are two-way: add both directions to the routing graph.
            graph[from_node].append((to_node, distance, segment))
            graph[to_node].append((from_node, distance, segment))

        queue = [(0.0, start_id, [node_map[start_id]], [])]
        visited = set()

        while queue:
            total_dist, current_id, path_nodes, path_segments = heapq.heappop(queue)

            if current_id in visited:
                continue
            visited.add(current_id)

            if current_id == end_id:
                speed = self.speeds_kmh.get(mode, 32.0)
                eta_minutes = max(1, round((total_dist / speed) * 60))
                return {
                    "found": True,
                    "nodes": path_nodes,
                    "segments": path_segments,
                    "total_distance_km": round(total_dist, 2),
                    "eta_minutes": eta_minutes,
                    "mode": mode,
                }

            for neighbor_id, dist, segment_info in graph.get(current_id, []):
                if neighbor_id not in visited:
                    heapq.heappush(
                        queue,
                        (
                            total_dist + dist,
                            neighbor_id,
                            path_nodes + [node_map[neighbor_id]],
                            path_segments + [segment_info],
                        ),
                    )

        return {
            "found": False,
            "nodes": [],
            "segments": [],
            "total_distance_km": 0,
            "eta_minutes": None,
            "mode": mode,
        }
