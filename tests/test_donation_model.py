import importlib.util
import sys
import types
from pathlib import Path

import pytest
from jinja2 import ChoiceLoader, DictLoader, Environment, FileSystemLoader


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _load_app_module_without_startup(module_name, relative_path):
    """Load a model module without importing the app's unrelated route tree."""
    app_package = types.ModuleType("app")
    app_package.__path__ = [str(PROJECT_ROOT / "app")]
    utils_package = types.ModuleType("app.utils")
    utils_package.__path__ = [str(PROJECT_ROOT / "app" / "utils")]
    db_module = types.ModuleType("app.utils.db")
    db_module.get_db_connection = lambda: None
    replacements = {
        "app": app_package,
        "app.utils": utils_package,
        "app.utils.db": db_module,
    }
    missing = object()
    previous = {name: sys.modules.get(name, missing) for name in replacements}
    sys.modules.update(replacements)
    try:
        module_path = PROJECT_ROOT / relative_path
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        for name, old_module in previous.items():
            if old_module is missing:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old_module


donationmodel = _load_app_module_without_startup(
    "donationmodel_under_test", Path("app") / "models" / "donationmodel.py"
)
rolemodel = _load_app_module_without_startup(
    "rolemodel_under_test", Path("app") / "models" / "role.py"
)


class FakeCursor:
    def __init__(self, rows=None, row=None):
        self.lastrowid = 42
        self.rowcount = 1
        self.executed = []
        self.rows = rows or []
        self.row = row or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def execute(self, sql, params=()):
        self.executed.append((sql, params))

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, rows=None, row=None):
        self.cursor_instance = FakeCursor(rows=rows, row=row)
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self):
        return self.cursor_instance

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


def test_create_generates_receipt_from_inserted_id_without_max_id_race(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(
        donationmodel,
        "get_db_connection",
        lambda: connection,
    )

    donation = donationmodel.DonationModel.create(
        user_id=7,
        donor_name="  Sam Donor ",
        donation_type="Cash",
        amount="125.50",
    )

    insert_sql, insert_params = connection.cursor_instance.executed[0]
    update_sql, update_params = connection.cursor_instance.executed[1]

    assert "INSERT INTO donations" in insert_sql
    assert insert_params[1] == "Sam Donor"
    assert insert_params[2] == "Cash"
    assert insert_params[3] == 125.5
    assert insert_params[-1].startswith("DON-PENDING-")
    assert update_sql == "UPDATE donations SET receipt_no = %s WHERE id = %s"
    assert update_params == ("DON-00042", 42)
    assert donation["receipt_no"] == "DON-00042"
    assert connection.committed
    assert not connection.rolled_back
    assert connection.closed


def test_create_accepts_valid_in_kind_donation(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(donationmodel, "get_db_connection", lambda: connection)

    donation = donationmodel.DonationModel.create(
        user_id=7,
        donor_name="Sam Donor",
        donation_type="In-kind",
        item_name="Blankets",
        quantity="12",
    )

    insert_params = connection.cursor_instance.executed[0][1]
    assert insert_params[2:6] == ("In-kind", None, "Blankets", 12)
    assert donation["donation_type"] == "In-kind"
    assert donation["quantity"] == 12
    assert connection.committed


def test_recent_returns_latest_donations(monkeypatch):
    rows = [{"receipt_no": "DON-00042"}, {"receipt_no": "DON-00041"}]
    connection = FakeConnection(rows=rows)
    monkeypatch.setattr(donationmodel, "get_db_connection", lambda: connection)

    donations = donationmodel.DonationModel.recent(limit=2)

    sql, params = connection.cursor_instance.executed[0]
    assert donations == rows
    assert "ORDER BY (d.status = 'pending') DESC" in sql
    assert params == (2,)
    assert connection.closed


def test_recent_for_user_returns_only_that_users_records(monkeypatch):
    rows = [{"receipt_no": "DON-00042", "status": "pending"}]
    connection = FakeConnection(rows=rows)
    monkeypatch.setattr(donationmodel, "get_db_connection", lambda: connection)

    donations = donationmodel.DonationModel.recent_for_user(user_id=7)

    sql, params = connection.cursor_instance.executed[0]
    assert donations == rows
    assert "WHERE user_id = %s" in sql
    assert params == (7, 100)


def test_find_receipt_is_scoped_to_the_donor_account(monkeypatch):
    row = {"receipt_no": "DON-00042", "user_id": 7}
    connection = FakeConnection(row=row)
    monkeypatch.setattr(donationmodel, "get_db_connection", lambda: connection)

    receipt = donationmodel.DonationModel.find_for_user("DON-00042", 7)

    sql, params = connection.cursor_instance.executed[0]
    assert receipt == row
    assert "WHERE receipt_no = %s AND user_id = %s" in sql
    assert params == ("DON-00042", 7)
    assert connection.closed


def test_review_accepts_verified_cash_amount(monkeypatch):
    connection = FakeConnection(
        row={
            "id": 42,
            "user_id": 7,
            "donor_name": "Sam Donor",
            "donation_type": "Online",
            "amount": 125.5,
            "item_name": None,
            "quantity": None,
            "receipt_no": "DON-00042",
        }
    )
    monkeypatch.setattr(donationmodel, "get_db_connection", lambda: connection)

    reviewed = donationmodel.DonationModel.review(
        donation_id=42,
        reviewer_id=1,
        decision="accepted",
        verified_amount="120.00",
    )

    update_sql, params = connection.cursor_instance.executed[1]
    assert "WHERE id = %s AND status = 'pending'" in update_sql
    assert params == ("accepted", 120.0, None, None, None, 1, 42)
    assert reviewed["status"] == "accepted"
    assert reviewed["verified_amount"] == 120.0
    assert connection.committed


def test_review_requires_rejection_reason_before_database_access(monkeypatch):
    def unexpected_connection():
        raise AssertionError("Invalid review input must not reach the database.")

    monkeypatch.setattr(donationmodel, "get_db_connection", unexpected_connection)

    with pytest.raises(ValueError, match="Enter a reason"):
        donationmodel.DonationModel.review(
            donation_id=42,
            reviewer_id=1,
            decision="rejected",
        )


def test_payment_settings_are_saved_without_generating_payment_details(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(donationmodel, "get_db_connection", lambda: connection)

    donationmodel.DonationModel.save_payment_settings(
        cash_location="Verified office",
        cash_phone="+977-9800000000",
        online_provider="Verified provider",
        online_account_name="ResponZa",
        online_account_number="1234567890",
        online_qr_payload="provider:verified-payload",
    )

    sql, params = connection.cursor_instance.executed[0]
    assert "INSERT INTO donation_payment_settings" in sql
    assert params == (
        "Verified office",
        "+977-9800000000",
        "Verified provider",
        "ResponZa",
        "1234567890",
        "provider:verified-payload",
    )
    assert connection.committed


def test_payment_settings_start_empty_until_admin_configures_them(monkeypatch):
    connection = FakeConnection()
    monkeypatch.setattr(donationmodel, "get_db_connection", lambda: connection)

    settings = donationmodel.DonationModel.payment_settings()

    assert settings == {
        "cash_location": "",
        "cash_phone": "",
        "online_provider": "",
        "online_account_name": "",
        "online_account_number": "",
        "online_qr_payload": "",
    }


def test_summary_returns_count_cash_total_and_in_kind_quantity(monkeypatch):
    connection = FakeConnection(
        row={"donation_count": 3, "cash_total": "125.50", "in_kind_units": 12}
    )
    monkeypatch.setattr(donationmodel, "get_db_connection", lambda: connection)

    summary = donationmodel.DonationModel.summary()

    summary_sql = connection.cursor_instance.executed[0][0]
    assert "THEN verified_amount ELSE 0 END" in summary_sql
    assert "THEN verified_quantity ELSE 0 END" in summary_sql
    assert summary == {
        "donation_count": 3,
        "cash_total": 125.5,
        "in_kind_units": 12,
    }


def test_donation_feature_is_available_to_users_and_admins():
    can_access = rolemodel.RoleModel.can_access

    assert can_access("user", ["donor"], "donations")
    assert not can_access("user", ["public"], "donations")
    assert "donations" not in rolemodel.RoleModel.feature_keys_for("user", ["public"])
    assert "donations" in rolemodel.RoleModel.feature_keys_for("user", ["donor"])
    assert can_access("admin", [], "donations")


def _render_donation_template(is_admin):
    loader = ChoiceLoader(
        [
            FileSystemLoader(str(PROJECT_ROOT / "app" / "templates")),
            DictLoader({"empty_base.html": "{% block content %}{% endblock %}"}),
        ]
    )
    environment = Environment(loader=loader, autoescape=True)
    template = environment.get_template("role_donations.html")
    return template.render(
        base_template="empty_base.html",
        app_name="ResponZa",
        is_admin_view=is_admin,
        region="Test Area",
        summary={"donation_count": 1, "cash_total": 125.5, "in_kind_units": 0},
        donations=[
            {
                "id": 42,
                "receipt_no": "DON-00042",
                "donor_name": "Sam Donor",
                "account_name": "Sam Account",
                "account_email": "sam@example.org",
                "donation_type": "Cash",
                "amount": 125.5,
                "item_name": None,
                "quantity": None,
                "note": "For relief",
                "status": "pending",
                "verified_amount": None,
                "verified_item_name": None,
                "verified_quantity": None,
                "review_note": None,
                "created_at": "2026-12-25",
            }
        ],
        donation_alerts=[
            {
                "receipt_no": "DON-00042",
                "account_name": "Sam Account",
                "account_email": "sam@example.org",
                "donation_type": "Cash",
                "amount": 125.5,
                "item_name": None,
                "quantity": None,
                "created_at": "2026-12-25",
                "status": "pending",
            }
        ],
        receipt={
            "receipt_no": "DON-00042",
            "donation_type": "Cash",
            "amount": 125.5,
            "status": "pending",
        }
        if not is_admin
        else None,
        receipt_qr="data:image/svg+xml;base64,PHN2Zy8+"
        if not is_admin
        else None,
        demo_payment_qr=None,
        cash_details={"location": "", "phone": ""},
        cash_is_demo=True,
        online_details={
            "provider": "",
            "account_name": "",
            "account_number": "",
        },
        online_is_demo=True,
        payment_settings={
            "cash_location": "",
            "cash_phone": "",
            "online_provider": "",
            "online_account_name": "",
            "online_account_number": "",
            "online_qr_payload": "",
        },
        user_name="Sam Donor",
        url_for=lambda _endpoint, **_kwargs: "/workspace/donations",
        csrf_token=lambda: "test-token",
    )


def test_donor_navigation_and_donation_page():
    sidebar = (PROJECT_ROOT / "app" / "templates" / "components" / "sidebar.html").read_text(
        encoding="utf-8"
    )
    page = _render_donation_template(is_admin=False)

    assert "url_for('roles.donations')" not in sidebar
    accessibility_page = (
        PROJECT_ROOT / "app" / "templates" / "accessibility" / "index.html"
    ).read_text(encoding="utf-8")
    assert "url_for('roles.donations')" in accessibility_page
    assert 'name="donation_type"' in page
    assert 'name="amount"' in page
    assert "In-kind donation only" in page
    assert 'placeholder="Material"' in page
    assert 'placeholder="Quantity"' in page
    assert "DEMO ONLY — NOT FOR REAL PAYMENTS" in page
    assert 'name="item_name"' in page
    assert 'name="quantity"' in page
    assert "Your donation records" in page
    assert "DON-00042" in page
    assert "Your donation receipt" in page
    assert "data:image/svg+xml;base64," in page
    assert "Sam Account" not in page
    assert "sam@example.org" not in page


def test_admin_navigation_and_donation_page():
    admin_sidebar = (
        PROJECT_ROOT / "app" / "templates" / "components" / "admin_sidebar.html"
    ).read_text(encoding="utf-8")
    page = _render_donation_template(is_admin=True)

    assert "url_for('roles.donations')" in admin_sidebar
    assert "All donation records" in page
    assert "Sam Account" in page
    assert "sam@example.org" in page
    assert "Recent donation notifications" in page
    assert "Rs 125.50" in page
    assert "Verified payment instructions" in page
    assert "Accept verified donation" in page
    assert "Reject / not found" in page
    assert "Your donation receipt" not in page
    assert "name=\"donation_type\"" not in page
    assert "Submit donation" not in page


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"donor_name": " "}, "Donor name is required."),
        (
            {"donation_type": "Unknown"},
            "Choose Cash, Online, or In-kind as the donation type.",
        ),
        ({"amount": "0"}, "Cash amount must be more than zero."),
        ({"amount": "-1"}, "Cash amount must be more than zero."),
        ({"amount": "invalid"}, "Enter a valid cash amount."),
        ({"amount": "nan"}, "Enter a valid cash amount."),
        (
            {"donation_type": "In-kind", "item_name": ""},
            "Enter the in-kind item type.",
        ),
        (
            {"donation_type": "In-kind", "item_name": "Blankets", "quantity": "0"},
            "In-kind quantity must be more than zero.",
        ),
        (
            {"donation_type": "In-kind", "item_name": "Blankets", "quantity": "invalid"},
            "Enter a valid in-kind quantity.",
        ),
        ({"note": "n" * 256}, "Note must be 255 characters or fewer."),
    ],
)
def test_create_rejects_invalid_donation_input_before_database_access(
    monkeypatch, overrides, message
):
    def unexpected_connection():
        raise AssertionError("Invalid input must be rejected before database access.")

    monkeypatch.setattr(donationmodel, "get_db_connection", unexpected_connection)
    values = {
        "user_id": 7,
        "donor_name": "Sam Donor",
        "donation_type": "Cash",
        "amount": "125.50",
        "item_name": "Blankets",
        "quantity": "2",
        "note": "",
    }
    values.update(overrides)

    with pytest.raises(ValueError, match=message):
        donationmodel.DonationModel.create(**values)
