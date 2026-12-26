
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.utils.db import get_db_connection
from app.utils.auth_guards import _load_verified_session_user
from app.models.role import RoleModel

inventory_bp = Blueprint("inventory", __name__)


@inventory_bp.before_request
def _require_inventory_access():
    """Allow relief camp coordinators and administrators to use inventory."""
    user, role = _load_verified_session_user()
    if not user:
        flash("Please sign in to continue.", "error")
        return redirect(url_for("auth.login"))
    if (role or "").lower() == "admin":
        return None
    role_keys = RoleModel.get_user_roles(user.get("id"), role)
    if not RoleModel.can_access(role, role_keys, "inventory"):
        flash("Your selected roles do not include the relief inventory feature.", "error")
        return redirect(url_for("dashboard.index"))
    return None


# INVENTORY DASHBOARD
@inventory_bp.route("/inventory")
def index():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT i.*, c.camp_name
        FROM relief_inventory i
        JOIN relief_camps c ON i.camp_id = c.id
        ORDER BY i.item_name
    """)

    items = cursor.fetchall()

    cursor.execute("SELECT * FROM relief_camps")
    camps = cursor.fetchall()

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM relief_inventory
    """)
    total_items = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT COALESCE(SUM(quantity), 0) AS total
        FROM relief_inventory
    """)
    total_stock = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM relief_inventory
        WHERE quantity <= min_stock
    """)
    low_stock = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT t.*, i.item_name, c.camp_name
        FROM inventory_transactions t
        JOIN relief_inventory i ON t.item_id = i.id
        JOIN relief_camps c ON i.camp_id = c.id
        ORDER BY t.created_at DESC
        LIMIT 20
    """)
    history = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "inventory.html",
        active_nav="inventory",
        base_template=(
            "admin_base.html" if session.get("user_role") == "admin" else "base.html"
        ),
        items=items,
        camps=camps,
        history=history,
        total_items=total_items,
        total_stock=total_stock,
        low_stock=low_stock
    )


# ADD INVENTORY ITEM
@inventory_bp.route("/inventory/add", methods=["POST"])
def add_item():

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        camp_id = int(request.form["camp_id"])
        quantity = int(request.form["quantity"])
        min_stock = int(request.form["min_stock"])

        if quantity < 0 or min_stock < 0:
            raise ValueError("Stock cannot be negative.")

        cursor.execute("""
            INSERT INTO relief_inventory
            (camp_id, item_name, category, quantity,
             min_stock, unit, barcode)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            camp_id,
            request.form["item_name"],
            request.form["category"],
            quantity,
            min_stock,
            request.form.get("unit", "units"),
            request.form.get("barcode") or None
        ))

        item_id = cursor.lastrowid

        if quantity > 0:
            cursor.execute("""
                INSERT INTO inventory_transactions
                (item_id, movement_type, quantity, notes)
                VALUES (%s, 'IN', %s, 'Initial stock')
            """, (item_id, quantity))

        conn.commit()
        flash("Inventory item added successfully!", "success")

    except (ValueError, KeyError):
        conn.rollback()
        flash("Please enter valid inventory details.", "error")

    except Exception:
        conn.rollback()
        flash("Unable to add inventory item.", "error")

    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("inventory.index"))


# CHECK IN / CHECK OUT
@inventory_bp.route("/inventory/movement", methods=["POST"])
def stock_movement():

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        item_id = int(request.form["item_id"])
        quantity = int(request.form["quantity"])
        movement = request.form["movement_type"]

        if quantity <= 0 or movement not in ["IN", "OUT"]:
            raise ValueError("Invalid stock movement.")

        conn.start_transaction()

        cursor.execute("""
            SELECT quantity, min_stock
            FROM relief_inventory
            WHERE id = %s
            FOR UPDATE
        """, (item_id,))

        item = cursor.fetchone()

        if not item:
            raise ValueError("Inventory item not found.")

        current_stock = item["quantity"]

        if movement == "OUT" and quantity > current_stock:
            raise ValueError("Insufficient stock available.")

        new_stock = (
            current_stock + quantity
            if movement == "IN"
            else current_stock - quantity
        )

        cursor.execute("""
            UPDATE relief_inventory
            SET quantity = %s
            WHERE id = %s
        """, (new_stock, item_id))

        cursor.execute("""
            INSERT INTO inventory_transactions
            (item_id, movement_type, quantity, notes)
            VALUES (%s, %s, %s, %s)
        """, (
            item_id,
            movement,
            quantity,
            request.form.get("notes", "")
        ))

        conn.commit()

        if new_stock <= item["min_stock"]:
            flash("Stock updated. Warning: This item is low on stock!", "warning")
        else:
            flash("Stock updated successfully!", "success")

    except ValueError as error:
        conn.rollback()
        flash(str(error), "error")

    except Exception:
        conn.rollback()
        flash("Unable to update stock.", "error")

    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("inventory.index"))


# BARCODE SEARCH
@inventory_bp.route("/inventory/search", methods=["GET", "POST"])
def search_item():

    item = None
    searched_barcode = ""
    not_found = False

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == "POST":

        barcode = request.form.get("barcode", "").strip()
        searched_barcode = barcode

        cursor.execute("""
            SELECT i.*, c.camp_name
            FROM relief_inventory i
            JOIN relief_camps c ON i.camp_id = c.id
            WHERE i.barcode = %s
        """, (barcode,))

        item = cursor.fetchone()

        if not item:
            not_found = True
            flash("Item not found.", "error")

    # Keep the rest of the dashboard populated when searching.
    cursor.execute("SELECT * FROM relief_camps")
    camps = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM relief_inventory")
    total_items = cursor.fetchone()["total"]

    cursor.execute("SELECT COALESCE(SUM(quantity), 0) AS total FROM relief_inventory")
    total_stock = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM relief_inventory WHERE quantity <= min_stock")
    low_stock = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT i.*, c.camp_name
        FROM relief_inventory i
        JOIN relief_camps c ON i.camp_id = c.id
        ORDER BY i.item_name
    """)
    items = cursor.fetchall()

    cursor.execute("""
        SELECT t.*, i.item_name, c.camp_name
        FROM inventory_transactions t
        JOIN relief_inventory i ON t.item_id = i.id
        JOIN relief_camps c ON i.camp_id = c.id
        ORDER BY t.created_at DESC
        LIMIT 20
    """)
    history = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "inventory.html",
        active_nav="inventory",
        base_template=(
            "admin_base.html" if session.get("user_role") == "admin" else "base.html"
        ),
        search_item=item,
        searched_barcode=searched_barcode,
        not_found=not_found,
        camps=camps,
        total_items=total_items,
        total_stock=total_stock,
        low_stock=low_stock,
        items=items,
        history=history,
    )
