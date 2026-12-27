"""Persistent in-app notification storage."""

import hashlib

from app.utils.db import get_db_connection


class NotificationModel:
    """Persist, retrieve, and dismiss in-app notifications in MySQL."""

    @staticmethod
    def ensure_schema():
        """Create the notification table in MySQL."""
        schema = """
            CREATE TABLE IF NOT EXISTS notifications (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                user_id VARCHAR(64) NOT NULL,
                source VARCHAR(32) NOT NULL,
                source_hash CHAR(64) NOT NULL,
                title VARCHAR(255) NOT NULL,
                area VARCHAR(255) NOT NULL DEFAULT '',
                message TEXT NOT NULL,
                severity VARCHAR(16) NOT NULL DEFAULT 'info',
                link VARCHAR(512) NULL,
                delivery_status VARCHAR(32) NOT NULL DEFAULT 'recorded',
                is_read TINYINT(1) NOT NULL DEFAULT 0,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (id),
                UNIQUE KEY uq_notifications_source (user_id, source, source_hash),
                KEY ix_notifications_inbox (user_id, is_read, created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(schema)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def create_notification(
        user_id,
        title,
        message,
        area="",
        severity="info",
        link=None,
        source="official_alert",
    ):
        """Persist one in-app notification for a user."""
        import uuid

        connection = get_db_connection()
        source_hash = hashlib.sha256(
            f"{title}:{message}:{uuid.uuid4()}".encode("utf-8")
        ).hexdigest()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO notifications (
                        user_id, source, source_hash, title, area, message,
                        severity, link, delivery_status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'active')
                    """,
                    (
                        str(user_id),
                        source,
                        source_hash,
                        title,
                        area or "",
                        message,
                        severity,
                        link,
                    ),
                )
            connection.commit()
            return cursor.lastrowid
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def sync_official_alerts(alerts, user_id):
        """Persist the current official alert feed without duplicating alerts."""
        if not alerts:
            return
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.executemany(
                    """
                    INSERT INTO notifications (
                        user_id, source, source_hash, title, area, message,
                        severity, link, delivery_status
                    )
                    VALUES (%s, 'official_alert', %s, %s, %s, %s, %s, %s, 'active')
                    ON DUPLICATE KEY UPDATE
                        id = LAST_INSERT_ID(id),
                        title = VALUES(title),
                        area = VALUES(area),
                        message = VALUES(message),
                        severity = VALUES(severity),
                        link = VALUES(link)
                    """,
                    [
                        (
                            str(user_id),
                            hashlib.sha256(
                                str(alert["id"]).encode("utf-8")
                            ).hexdigest(),
                            alert["title"],
                            alert["area"],
                            alert["description"],
                            alert["severity"],
                            f"/alerts?type={alert['disaster_type']}&near={alert['zone_id']}",
                        )
                        for alert in alerts
                    ],
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def list_for_user(user_id, limit=20):
        params = (str(user_id), max(1, min(int(limit), 100)))

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, source, title, area, message, severity, link,
                           delivery_status, is_read, created_at
                    FROM notifications
                    WHERE user_id = %s
                      AND source IN (
                          'official_alert', 'donation_submission', 'donation_status'
                      )
                      AND delivery_status <> 'dismissed'
                    ORDER BY created_at DESC, id DESC
                    LIMIT %s
                    """,
                    params,
                )
                rows = cursor.fetchall()
        finally:
            connection.close()

        return NotificationModel._apply_preferences(user_id, rows)

    @staticmethod
    def _apply_preferences(user_id, rows):
        """Hide switched-off categories and mark quiet-hour mutes (US 4.2)."""
        from app.models.notificationpreferencemodel import (
            NotificationPreferenceModel,
        )

        try:
            preferences = NotificationPreferenceModel.get(user_id)
        except Exception:
            preferences = dict(NotificationPreferenceModel.DEFAULT_PREFERENCES)

        quiet = NotificationPreferenceModel.in_quiet_hours(preferences)
        allowed = []
        for row in rows:
            severity = (row.get("severity") or "").lower()
            is_critical = severity == "critical"
            # Critical safety alerts cannot be switched off.
            if not preferences.get("broadcasts", True) and not is_critical:
                continue
            item = NotificationModel._with_template_fields(row)
            item["muted"] = quiet and not is_critical
            allowed.append(item)
        return allowed

    @staticmethod
    def unread_count(user_id):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS unread_count FROM notifications
                    WHERE user_id = %s
                      AND source IN (
                          'official_alert', 'donation_submission', 'donation_status'
                      )
                      AND is_read = 0
                      AND delivery_status <> 'dismissed'
                    """,
                    (str(user_id),),
                )
                return cursor.fetchone()["unread_count"]
        finally:
            connection.close()

    @staticmethod
    def notify_admins_donation(donation):
        donation_type = donation["donation_type"]
        if donation_type == "In-kind":
            details = f"{donation['item_name']} × {donation['quantity']}"
        else:
            details = f"Rs {float(donation['amount']):.2f}"
        source_hash = hashlib.sha256(
            f"donation-submission:{donation['receipt_no']}".encode("utf-8")
        ).hexdigest()

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT id FROM users WHERE role = 'admin'")
                admin_ids = [str(row["id"]) for row in (cursor.fetchall() or [])]
                if not admin_ids:
                    return 0
                cursor.executemany(
                    """
                    INSERT INTO notifications (
                        user_id, source, source_hash, title, area, message,
                        severity, link, delivery_status
                    )
                    VALUES (%s, 'donation_submission', %s, %s, %s, %s,
                            'info', '/workspace/donations', 'recorded')
                    ON DUPLICATE KEY UPDATE
                        title = VALUES(title),
                        area = VALUES(area),
                        message = VALUES(message),
                        link = VALUES(link)
                    """,
                    [
                        (
                            admin_id,
                            source_hash,
                            "New donation to review",
                            donation["receipt_no"],
                            (
                                f"{donation['donor_name']} submitted a "
                                f"{donation_type} donation: {details}. "
                                "Pending verification."
                            ),
                        )
                        for admin_id in admin_ids
                    ],
                )
            connection.commit()
            return len(admin_ids)
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def notify_donation_status(donation):
        status = donation["status"]
        if status == "accepted":
            if donation["donation_type"] == "In-kind":
                verified_details = (
                    f"{donation['verified_item_name']} × "
                    f"{donation['verified_quantity']}"
                )
            else:
                verified_details = (
                    f"Rs {float(donation['verified_amount']):.2f}"
                )
            title = "Donation accepted"
            message = (
                f"Your donation {donation['receipt_no']} was accepted. "
                f"Verified donation: {verified_details}."
            )
            severity = "info"
        else:
            title = "Donation rejected"
            message = (
                f"Your donation {donation['receipt_no']} was rejected. "
                f"Reason: {donation['review_note']}"
            )
            severity = "warning"

        source_hash = hashlib.sha256(
            f"donation-status:{donation['receipt_no']}:{status}".encode("utf-8")
        ).hexdigest()
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO notifications (
                        user_id, source, source_hash, title, area, message,
                        severity, link, delivery_status
                    )
                    VALUES (%s, 'donation_status', %s, %s, %s, %s,
                            %s, %s, 'recorded')
                    ON DUPLICATE KEY UPDATE
                        title = VALUES(title),
                        area = VALUES(area),
                        message = VALUES(message),
                        severity = VALUES(severity),
                        link = VALUES(link)
                    """,
                    (
                        str(donation["user_id"]),
                        source_hash,
                        title,
                        donation["receipt_no"],
                        message,
                        severity,
                        f"/workspace/donations?receipt={donation['receipt_no']}",
                    ),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def mark_read(notification_id, user_id):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE notifications
                    SET is_read = 1
                    WHERE id = %s AND user_id = %s
                    """,
                    (notification_id, str(user_id)),
                )
                updated = cursor.rowcount
            connection.commit()
            return updated > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def mark_all_read(user_id):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                updated = cursor.execute(
                    """
                    UPDATE notifications
                    SET is_read = 1
                    WHERE user_id = %s AND is_read = 0
                    """,
                    (str(user_id),),
                )
            connection.commit()
            return updated
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def delete(notification_id, user_id):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE notifications
                    SET delivery_status = 'dismissed', is_read = 1
                    WHERE id = %s AND user_id = %s
                      AND delivery_status <> 'dismissed'
                    """,
                    (notification_id, str(user_id)),
                )
                dismissed = cursor.rowcount
            connection.commit()
            return dismissed > 0
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def delete_all(user_id):
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                dismissed = cursor.execute(
                    """
                    UPDATE notifications
                    SET delivery_status = 'dismissed', is_read = 1
                    WHERE user_id = %s AND delivery_status <> 'dismissed'
                    """,
                    (str(user_id),),
                )
            connection.commit()
            return dismissed
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _with_template_fields(notification):
        row = dict(notification)
        created_at = row.get("created_at")
        row["description"] = row["message"]
        row["issued_at"] = (
            created_at.strftime("%Y-%m-%d %H:%M")
            if created_at and hasattr(created_at, "strftime")
            else str(created_at or "")
        )
        row["date"] = row["issued_at"]
        row["status"] = row["delivery_status"]
        return row
