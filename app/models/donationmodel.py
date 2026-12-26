"""Cash and in-kind donation records (User Story 7.2)."""

import math
from uuid import uuid4

from app.utils.db import get_db_connection


class DonationModel:
    """Store donations and return the public ledger summary."""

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
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id),
                        UNIQUE KEY uq_donations_receipt_no (receipt_no),
                        KEY idx_donations_user (user_id),
                        CONSTRAINT fk_donations_user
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
        donor_name: str,
        donation_type: str,
        amount=None,
        item_name: str = "",
        quantity=None,
        note: str = "",
    ) -> dict:
        clean_name = (donor_name or "").strip()
        clean_type = (donation_type or "").strip()
        if clean_type not in ("Cash", "In-kind"):
            raise ValueError("Choose either Cash or In-kind as the donation type.")
        if not clean_name:
            raise ValueError("Donor name is required.")

        clean_item = (item_name or "").strip() or None
        clean_note = (note or "").strip() or None
        if clean_note and len(clean_note) > 255:
            raise ValueError("Note must be 255 characters or fewer.")
        clean_amount = None
        clean_quantity = None

        if clean_type == "Cash":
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
    def recent(limit: int = 20) -> list:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT d.id, d.user_id, d.donor_name, d.donation_type, d.amount,
                           d.item_name, d.quantity, d.note, d.receipt_no, d.created_at,
                           COALESCE(u.full_name, 'Unknown user') AS account_name,
                           u.email AS account_email
                    FROM donations d
                    LEFT JOIN users u ON u.id = d.user_id
                    ORDER BY d.created_at DESC, d.id DESC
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
                    SELECT COUNT(*) AS donation_count,
                           COALESCE(SUM(CASE WHEN donation_type = 'Cash'
                                             THEN amount ELSE 0 END), 0) AS cash_total,
                           COALESCE(SUM(CASE WHEN donation_type = 'In-kind'
                                             THEN quantity ELSE 0 END), 0) AS in_kind_units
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
