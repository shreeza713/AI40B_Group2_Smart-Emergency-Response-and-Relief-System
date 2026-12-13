import heapq


class Pathfinder:
    def __init__(self, speeds_kmh=None):
        self.speeds_kmh = speeds_kmh or {
            "walking": 4.8,
            "vehicle": 32.0
        }

    def calculate_safe_route(self, nodes, segments, start_id, end_id, mode="vehicle"):
        node_map = {n["node_id"]: n for n in nodes}
        graph = {n["node_id"]: [] for n in nodes}

        for seg in segments:
            if seg["is_blocked"]:
                continue
            if mode == "vehicle" and not seg["vehicle_allowed"]:
                continue

            graph[seg["from_node"]].append((
                seg["to_node"],
                float(seg["distance_km"]),
                seg
            ))

        pq = [(0.0, start_id, [node_map[start_id]], [])]
        visited = set()

        while pq:
            total_dist, curr_id, path_nodes, path_segs = heapq.heappop(pq)

            if curr_id in visited:
                continue
            visited.add(curr_id)

            if curr_id == end_id:
                speed = self.speeds_kmh.get(mode, 32.0)
                eta_minutes = max(1, round((total_dist / speed) * 60))
                return {
                    "found": True,
                    "nodes": path_nodes,
                    "segments": path_segs,
                    "total_distance_km": round(total_dist, 2),
                    "eta_minutes": eta_minutes,
                    "mode": mode
                }

            for neighbor_id, dist, seg_info in graph.get(curr_id, []):
                if neighbor_id not in visited:
                    heapq.heappush(
                        pq,
                        (
                            total_dist + dist,
                            neighbor_id,
                            path_nodes + [node_map[neighbor_id]],
                            path_segs + [seg_info]
                        )
                    )

        return {
            "found": False,
            "nodes": [],
            "segments": [],
            "total_distance_km": 0,
            "eta_minutes": None,
            "mode": mode
        }