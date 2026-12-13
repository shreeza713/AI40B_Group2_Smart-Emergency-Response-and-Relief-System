import mysql.connector


class RouteModel:
    def __init__(self, host="localhost", user="root", password="your_mysql_password", database="responza_db"):
        self.host = host
        self.user = user
        self.password = password
        self.database = database

    def get_connection(self):
        return mysql.connector.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            database=self.database
        )

    def fetch_all_nodes(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM map_nodes")
        nodes = cursor.fetchall()
        cursor.close()
        conn.close()
        return nodes

    def fetch_all_segments(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT
                s.*,
                n1.x_coord AS x1,
                n1.y_coord AS y1,
                n2.x_coord AS x2,
                n2.y_coord AS y2
            FROM road_segments s
            JOIN map_nodes n1 ON s.from_node = n1.node_id
            JOIN map_nodes n2 ON s.to_node = n2.node_id
        """)
        segments = cursor.fetchall()
        cursor.close()
        conn.close()
        return segments

    def fetch_incidents(self, active_layers):
        if not active_layers:
            return []
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        placeholders = ", ".join(["%s"] * len(active_layers))
        query = (
            f"SELECT * FROM active_incidents "
            f"WHERE category IN ({placeholders}) "
            f"ORDER BY distance_away_km ASC"
        )
        cursor.execute(query, tuple(active_layers))
        incidents = cursor.fetchall()
        cursor.close()
        conn.close()
        return incidents

    def report_road_hazard(self, segment_id, hazard_title, location_name):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT from_node, to_node FROM road_segments WHERE segment_id = %s",
            (segment_id,)
        )
        seg = cursor.fetchone()

        if seg:
            cursor.execute("""
                UPDATE road_segments
                SET is_blocked = TRUE, hazard_reason = %s
                WHERE (from_node = %s AND to_node = %s)
                   OR (from_node = %s AND to_node = %s)
            """, (hazard_title, seg["from_node"], seg["to_node"], seg["to_node"], seg["from_node"]))

            cursor.execute("""
                SELECT AVG(x_coord) AS mx, AVG(y_coord) AS my
                FROM map_nodes
                WHERE node_id IN (%s, %s)
            """, (seg["from_node"], seg["to_node"]))
            coords = cursor.fetchone()

            cursor.execute("""
                INSERT INTO active_incidents
                    (title, location_name, severity, category, distance_away_km, x_coord, y_coord, blocks_segment_id)
                VALUES (%s, %s, 'critical', 'traffic_road', 1.2, %s, %s, %s)
            """, (hazard_title, location_name, int(coords["mx"]), int(coords["my"]), segment_id))

        conn.commit()
        cursor.close()
        conn.close()

    def reset_all_hazards(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE road_segments SET is_blocked = FALSE, hazard_reason = NULL")
        cursor.execute("DELETE FROM active_incidents WHERE blocks_segment_id IS NOT NULL")
        conn.commit()
        cursor.close()
        conn.close()