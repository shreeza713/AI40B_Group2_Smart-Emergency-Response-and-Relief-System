"""Response feedback records (User Story 10.1)."""

from app.utils.db import get_db_connection


class FeedbackModel:
    """Store 1 to 5 star feedback for resolved emergency responses."""

    @staticmethod
    def ensure_schema():
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS response_feedback (
                        id INT NOT NULL AUTO_INCREMENT,
                        user_id INT NOT NULL,
                        report_reference VARCHAR(32) NULL,
                        rating TINYINT NOT NULL,
                        comments VARCHAR(600) NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        KEY idx_feedback_user (user_id),
                        CONSTRAINT fk_feedback_user
                            FOREIGN KEY (user_id) REFERENCES users (id)
                            ON DELETE CASCADE ON UPDATE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                      COLLATE=utf8mb4_unicode_ci
                    """
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def create(
        user_id: int,
        rating,
        report_reference: str = "",
        comments: str = "",
    ) -> dict:
        try:
            clean_rating = int(rating)
        except (TypeError, ValueError) as exc:
            raise ValueError("Choose a rating from 1 to 5 stars.") from exc
        if clean_rating < 1 or clean_rating > 5:
            raise ValueError("Choose a rating from 1 to 5 stars.")

        clean_reference = (report_reference or "").strip()[:32] or None
        clean_comments = (comments or "").strip()[:600] or None

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO response_feedback (
                        user_id, report_reference, rating, comments
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (user_id, clean_reference, clean_rating, clean_comments),
                )
                feedback_id = cursor.lastrowid
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

        return {
            "id": feedback_id,
            "rating": clean_rating,
            "report_reference": clean_reference,
            "comments": clean_comments,
        }

    @staticmethod
    def recent(limit: int = 20) -> list:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, report_reference, rating, comments, created_at
                    FROM response_feedback
                    ORDER BY created_at DESC, id DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                return list(cursor.fetchall() or [])
        finally:
            connection.close()

    @staticmethod
    def summary() -> dict:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS feedback_count,
                           COALESCE(AVG(rating), 0) AS average_rating
                    FROM response_feedback
                    """
                )
                row = cursor.fetchone() or {}
        finally:
            connection.close()
        return {
            "feedback_count": int(row.get("feedback_count") or 0),
            "average_rating": round(float(row.get("average_rating") or 0), 2),
        }
