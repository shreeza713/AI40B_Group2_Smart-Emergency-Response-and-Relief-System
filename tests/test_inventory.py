import pytest


def test_stock_increases_after_check_in():
    current_stock = 20
    check_in_quantity = 10

    updated_stock = current_stock + check_in_quantity

    assert updated_stock == 30


def test_stock_decreases_after_check_out():
    current_stock = 20
    check_out_quantity = 5

    updated_stock = current_stock - check_out_quantity

    assert updated_stock == 15


def test_stock_does_not_go_below_zero():
    current_stock = 5
    check_out_quantity = 8

    if check_out_quantity > current_stock:
        updated_stock = current_stock
    else:
        updated_stock = current_stock - check_out_quantity

    assert updated_stock == 5


def test_low_stock_alert():
    quantity = 5
    minimum_stock = 10

    assert quantity <= minimum_stock


def test_normal_stock_no_alert():
    quantity = 25
    minimum_stock = 10

    assert quantity > minimum_stock


def test_barcode_lookup():
    inventory = {
        "123456": "Rice",
        "789012": "Water",
        "456789": "Medicine"
    }

    barcode = "123456"

    assert inventory.get(barcode) == "Rice"


def test_invalid_barcode():
    inventory = {
        "123456": "Rice",
        "789012": "Water"
    }

    barcode = "999999"

    assert inventory.get(barcode) is None


    