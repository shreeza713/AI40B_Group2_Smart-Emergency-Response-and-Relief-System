from app.utils.db import get_db_connection


class NavigationModel:
    @staticmethod
    def fetch_locations():
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, area, pos_x, pos_y FROM locations ORDER BY id ASC"
        )
        locations = cursor.fetchall()
        cursor.close()
        conn.close()
        return locations

    @staticmethod
    def fetch_location_by_id(location_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, area, pos_x, pos_y FROM locations WHERE id = %s",
            (location_id,)
        )
        location = cursor.fetchone()
        cursor.close()
        conn.close()
        return location

    @staticmethod
    def fetch_safe_route(start_id, end_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, route_name, distance_km, vehicle_mins, walking_mins,
                   status, hazard_note, svg_path, label_x, label_y
            FROM road_segments
            WHERE start_location_id = %s
              AND end_location_id = %s
              AND status = 'open'
            ORDER BY distance_km ASC
            LIMIT 1
            """,
            (start_id, end_id)
        )
        route = cursor.fetchone()
        cursor.close()
        conn.close()
        return route

    @staticmethod
    def fetch_blocked_routes(start_id, end_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, route_name, distance_km, vehicle_mins, walking_mins,
                   status, hazard_note, svg_path, label_x, label_y
            FROM road_segments
            WHERE start_location_id = %s
              AND end_location_id = %s
              AND status IN ('blocked', 'damaged')
            ORDER BY id ASC
            """,
            (start_id, end_id)
        )
        blocked = cursor.fetchall()
        cursor.close()
        conn.close()
        return blocked