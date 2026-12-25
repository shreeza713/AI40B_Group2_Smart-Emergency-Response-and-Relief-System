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
