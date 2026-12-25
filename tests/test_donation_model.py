import pytest

from app.models import donationmodel


class FakeCursor:
    def __init__(self):
        self.lastrowid = 42
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def execute(self, sql, params=()):
        self.executed.append((sql, params))


class FakeConnection:
    def __init__(self):
        self.cursor_instance = FakeCursor()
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
    assert insert_params[-1].startswith("DON-PENDING-")
    assert update_sql == "UPDATE donations SET receipt_no = %s WHERE id = %s"
    assert update_params == ("DON-00042", 42)
    assert donation["receipt_no"] == "DON-00042"
    assert connection.committed
    assert not connection.rolled_back
    assert connection.closed


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"donor_name": " "}, "Donor name is required."),
        (
            {"donation_type": "Unknown"},
            "Choose either Cash or In-kind as the donation type.",
        ),
        ({"amount": "0"}, "Cash amount must be more than zero."),
        ({"amount": "nan"}, "Enter a valid cash amount."),
        (
            {"donation_type": "In-kind", "item_name": ""},
            "Enter the in-kind item type.",
        ),
        (
            {"donation_type": "In-kind", "item_name": "Blankets", "quantity": "0"},
            "In-kind quantity must be more than zero.",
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
