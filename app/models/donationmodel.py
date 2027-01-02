"""Cash and in-kind donation records (User Story 7.2)."""

import math
from uuid import uuid4

from app.utils.db import get_db_connection


class DonationModel:
    """Store donation submissions, payment instructions, and review results."""

    @staticmethod
    def ensure_schema():
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS donations (
                        id INT NOT NULL AUTO_INCREMENT,
                        user_id INT NOT NULL,
                        donor_name VARCHAR(120) NOT NULL,
                        donation_type VARCHAR(16) NOT NULL DEFAULT 'Cash',
                        amount DECIMAL(12, 2) NULL,
                        item_name VARCHAR(160) NULL,
                        quantity INT NULL,
                        note VARCHAR(255) NULL,
                        receipt_no VARCHAR(40) NOT NULL,
                        status VARCHAR(16) NOT NULL DEFAULT 'pending',
                        verified_amount DECIMAL(12, 2) NULL,
                        verified_item_name VARCHAR(160) NULL,
                        verified_quantity INT NULL,
                        review_note VARCHAR(255) NULL,
                        reviewed_by INT NULL,
                        reviewed_at TIMESTAMP NULL DEFAULT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        UNIQUE KEY uq_donations_receipt_no (receipt_no),
                        KEY idx_donations_user (user_id),
                        KEY idx_donations_status (status, created_at),
                        CONSTRAINT fk_donations_user
                            FOREIGN KEY (user_id) REFERENCES users (id)
                            ON DELETE CASCADE ON UPDATE CASCADE
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                      COLLATE=utf8mb4_unicode_ci
                    """
                )
                cursor.execute("SHOW COLUMNS FROM donations")
                columns = {
                    row["Field"] for row in (cursor.fetchall() or [])
                }
                required_columns = {
                    "status": "VARCHAR(16) NOT NULL DEFAULT 'pending'",
                    "verified_amount": "DECIMAL(12, 2) NULL",
                    "verified_item_name": "VARCHAR(160) NULL",
                    "verified_quantity": "INT NULL",
                    "review_note": "VARCHAR(255) NULL",
                    "reviewed_by": "INT NULL",
                    "reviewed_at": "TIMESTAMP NULL DEFAULT NULL",
                }
                for column, definition in required_columns.items():
                    if column not in columns:
                        cursor.execute(
                            f"ALTER TABLE donations ADD COLUMN {column} {definition}"
                        )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS donation_payment_settings (
                        id TINYINT UNSIGNED NOT NULL,
                        cash_location VARCHAR(255) NOT NULL DEFAULT '',
                        cash_phone VARCHAR(32) NOT NULL DEFAULT '',
                        online_provider VARCHAR(100) NOT NULL DEFAULT '',
                        online_account_name VARCHAR(120) NOT NULL DEFAULT '',
                        online_account_number VARCHAR(64) NOT NULL DEFAULT '',
                        online_qr_payload TEXT NULL,
                        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
                        PRIMARY KEY (id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                      COLLATE=utf8mb4_unicode_ci
                    """
                )
                cursor.execute(
                    "INSERT IGNORE INTO donation_payment_settings (id) VALUES (1)"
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
        donor_name: str,
        donation_type: str,
        amount=None,
        item_name: str = "",
        quantity=None,
        note: str = "",
    ) -> dict:
        clean_name = (donor_name or "").strip()
        clean_type = (donation_type or "").strip()
        if clean_type not in ("Cash", "Online", "In-kind"):
            raise ValueError("Choose Cash, Online, or In-kind as the donation type.")
        if not clean_name:
            raise ValueError("Donor name is required.")

        clean_item = (item_name or "").strip() or None
        clean_note = (note or "").strip() or None
        if clean_note and len(clean_note) > 255:
            raise ValueError("Note must be 255 characters or fewer.")
        clean_amount = None
        clean_quantity = None

        if clean_type in ("Cash", "Online"):
            try:
                clean_amount = float(amount)
            except (TypeError, ValueError) as exc:
                raise ValueError("Enter a valid cash amount.") from exc
            if not math.isfinite(clean_amount):
                raise ValueError("Enter a valid cash amount.")
            if clean_amount <= 0:
                raise ValueError("Cash amount must be more than zero.")
        else:
            if not clean_item:
                raise ValueError("Enter the in-kind item type.")
            try:
                clean_quantity = int(quantity)
            except (TypeError, ValueError) as exc:
                raise ValueError("Enter a valid in-kind quantity.") from exc
            if clean_quantity <= 0:
                raise ValueError("In-kind quantity must be more than zero.")

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                # Keep the temporary receipt inside receipt_no VARCHAR(40).
                receipt_no = f"DON-PENDING-{uuid4().hex[:20]}"
                cursor.execute(
                    """
                    INSERT INTO donations (
                        user_id, donor_name, donation_type, amount,
                        item_name, quantity, note, receipt_no
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        user_id,
                        clean_name,
                        clean_type,
                        clean_amount,
                        clean_item,
                        clean_quantity,
                        clean_note,
                        receipt_no,
                    ),
                )
                donation_id = cursor.lastrowid
                receipt_no = f"DON-{int(donation_id):05d}"
                cursor.execute(
                    "UPDATE donations SET receipt_no = %s WHERE id = %s",
                    (receipt_no, donation_id),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

        return {
            "id": donation_id,
            "receipt_no": receipt_no,
            "donor_name": clean_name,
            "donation_type": clean_type,
            "amount": clean_amount,
            "item_name": clean_item,
            "quantity": clean_quantity,
        }

    @staticmethod
    def recent(limit: int | None = 20) -> list:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                query = """
                    SELECT d.id, d.user_id, d.donor_name, d.donation_type, d.amount,
                           d.item_name, d.quantity, d.note, d.receipt_no, d.created_at,
                           d.status, d.verified_amount, d.verified_item_name,
                           d.verified_quantity, d.review_note, d.reviewed_at,
                           COALESCE(u.full_name, 'Unknown user') AS account_name,
                           u.email AS account_email
                    FROM donations d
                    LEFT JOIN users u ON u.id = d.user_id
                    ORDER BY (d.status = 'pending') DESC, d.created_at DESC, d.id DESC
                """
                params = ()
                if limit is not None:
                    query += " LIMIT %s"
                    params = (limit,)
                cursor.execute(query, params)
                return list(cursor.fetchall() or [])
        finally:
            connection.close()

    @staticmethod
    def recent_for_user(user_id: int, limit: int = 100) -> list:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, donor_name, donation_type, amount, item_name,
                           quantity, note, receipt_no, created_at, status,
                           verified_amount, verified_item_name, verified_quantity,
                           review_note, reviewed_at
                    FROM donations
                    WHERE user_id = %s
                    ORDER BY created_at DESC, id DESC
                    LIMIT %s
                    """,
                    (user_id, limit),
                )
                return list(cursor.fetchall() or [])
        finally:
            connection.close()

    @staticmethod
    def find_for_user(receipt_no: str, user_id: int) -> dict | None:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, donor_name, donation_type, amount, item_name,
                           quantity, note, receipt_no, created_at, status,
                           verified_amount, verified_item_name, verified_quantity,
                           review_note, reviewed_at
                    FROM donations
                    WHERE receipt_no = %s AND user_id = %s
                    LIMIT 1
                    """,
                    (receipt_no, user_id),
                )
                return cursor.fetchone()
        finally:
            connection.close()

    @staticmethod
    def review(
        donation_id: int,
        reviewer_id: int,
        decision: str,
        verified_amount=None,
        verified_item_name: str = "",
        verified_quantity=None,
        review_note: str = "",
    ) -> dict:
        clean_decision = (decision or "").strip().lower()
        if clean_decision not in ("accepted", "rejected"):
            raise ValueError("Choose whether to accept or reject this donation.")

        clean_note = (review_note or "").strip()
        if len(clean_note) > 255:
            raise ValueError("Review note must be 255 characters or fewer.")
        if clean_decision == "rejected" and not clean_note:
            raise ValueError("Enter a reason before rejecting a donation.")

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, user_id, donor_name, donation_type, amount,
                           item_name, quantity, receipt_no
                    FROM donations
                    WHERE id = %s AND status = 'pending'
                    FOR UPDATE
                    """,
                    (donation_id,),
                )
                donation = cursor.fetchone()
                if not donation:
                    raise ValueError("This donation is missing or already reviewed.")

                clean_amount = None
                clean_item = None
                clean_quantity = None
                if clean_decision == "accepted":
                    if donation["donation_type"] in ("Cash", "Online"):
                        try:
                            clean_amount = float(verified_amount)
                        except (TypeError, ValueError) as exc:
                            raise ValueError("Enter the verified donation amount.") from exc
                        if not math.isfinite(clean_amount) or clean_amount <= 0:
                            raise ValueError("Verified amount must be more than zero.")
                    else:
                        clean_item = (verified_item_name or "").strip()
                        if not clean_item:
                            raise ValueError("Enter the verified in-kind material.")
                        try:
                            clean_quantity = int(verified_quantity)
                        except (TypeError, ValueError) as exc:
                            raise ValueError("Enter the verified in-kind quantity.") from exc
                        if clean_quantity <= 0:
                            raise ValueError("Verified quantity must be more than zero.")

                cursor.execute(
                    """
                    UPDATE donations
                    SET status = %s, verified_amount = %s,
                        verified_item_name = %s, verified_quantity = %s,
                        review_note = %s, reviewed_by = %s,
                        reviewed_at = CURRENT_TIMESTAMP
                    WHERE id = %s AND status = 'pending'
                    """,
                    (
                        clean_decision,
                        clean_amount,
                        clean_item,
                        clean_quantity,
                        clean_note or None,
                        reviewer_id,
                        donation_id,
                    ),
                )
                if cursor.rowcount != 1:
                    raise ValueError("This donation is missing or already reviewed.")
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

        return {
            **donation,
            "status": clean_decision,
            "verified_amount": clean_amount,
            "verified_item_name": clean_item,
            "verified_quantity": clean_quantity,
            "review_note": clean_note or None,
        }

    @staticmethod
    def payment_settings() -> dict:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT cash_location, cash_phone, online_provider,
                           online_account_name, online_account_number,
                           online_qr_payload
                    FROM donation_payment_settings
                    WHERE id = 1
                    """
                )
                return cursor.fetchone() or {
                    "cash_location": "",
                    "cash_phone": "",
                    "online_provider": "",
                    "online_account_name": "",
                    "online_account_number": "",
                    "online_qr_payload": "",
                }
        finally:
            connection.close()

    @staticmethod
    def save_payment_settings(
        cash_location: str,
        cash_phone: str,
        online_provider: str,
        online_account_name: str,
        online_account_number: str,
        online_qr_payload: str,
    ) -> None:
        values = {
            "cash_location": ((cash_location or "").strip(), 255),
            "cash_phone": ((cash_phone or "").strip(), 32),
            "online_provider": ((online_provider or "").strip(), 100),
            "online_account_name": ((online_account_name or "").strip(), 120),
            "online_account_number": ((online_account_number or "").strip(), 64),
            "online_qr_payload": ((online_qr_payload or "").strip(), 2048),
        }
        for field, (value, max_length) in values.items():
            if len(value) > max_length:
                raise ValueError(
                    f"{field.replace('_', ' ').capitalize()} must be "
                    f"{max_length} characters or fewer."
                )

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO donation_payment_settings (
                        id, cash_location, cash_phone, online_provider,
                        online_account_name, online_account_number, online_qr_payload
                    )
                    VALUES (1, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        cash_location = VALUES(cash_location),
                        cash_phone = VALUES(cash_phone),
                        online_provider = VALUES(online_provider),
                        online_account_name = VALUES(online_account_name),
                        online_account_number = VALUES(online_account_number),
                        online_qr_payload = VALUES(online_qr_payload)
                    """,
                    tuple(setting[0] for setting in values.values()),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def summary() -> dict:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(CASE WHEN status = 'accepted' THEN 1 END) AS donation_count,
                           COALESCE(SUM(CASE WHEN status = 'accepted'
                                             AND donation_type IN ('Cash', 'Online')
                                             THEN verified_amount ELSE 0 END), 0) AS cash_total,
                           COALESCE(SUM(CASE WHEN status = 'accepted'
                                             AND donation_type = 'In-kind'
                                             THEN verified_quantity ELSE 0 END), 0) AS in_kind_units
                    FROM donations
                    """
                )
                row = cursor.fetchone() or {}
        finally:
            connection.close()
        return {
            "donation_count": int(row.get("donation_count") or 0),
            "cash_total": float(row.get("cash_total") or 0),
            "in_kind_units": int(row.get("in_kind_units") or 0),
        }
