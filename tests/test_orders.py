from decimal import Decimal

import pytest


def D(value):
    return Decimal(str(value))


def order(client, *items):
    return client.post(
        "/api/orders", json={"items": [{"sku": s, "quantity": q} for s, q in items]}
    )


def stock_of(client, product):
    return client.get(f"/api/products/{product['id']}").json()["stock"]


def test_successful_order_reserves_stock(client, make_product):
    a = make_product(sku="A", price="10.50", stock=10)
    b = make_product(sku="B", price="2.00", stock=5)
    resp = order(client, ("A", 3), ("B", 5))
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "Reserved" and body["cancelled_at"] is None
    assert D(body["total"]) == D("41.50")
    assert {(i["sku"], i["quantity"]) for i in body["items"]} == {("A", 3), ("B", 5)}
    assert stock_of(client, a) == 7
    assert stock_of(client, b) == 0


def test_get_order_returns_items(client, make_product):
    make_product(sku="A", price="4.00", stock=10)
    created = order(client, ("A", 2)).json()
    resp = client.get(f"/api/orders/{created['id']}")
    assert resp.status_code == 200
    item = resp.json()["items"][0]
    assert item["sku"] == "A" and item["quantity"] == 2
    assert D(item["unit_price"]) == D("4.00") and D(item["line_total"]) == D("8.00")


def test_order_exactly_for_whole_stock(client, make_product):
    a = make_product(sku="A", stock=4)
    assert order(client, ("A", 4)).status_code == 201
    assert stock_of(client, a) == 0
    assert order(client, ("A", 1)).status_code == 409


def test_insufficient_stock_has_no_partial_write(client, make_product, sql):
    a = make_product(sku="A", stock=10)
    b = make_product(sku="B", stock=2)
    resp = order(client, ("A", 5), ("B", 3))
    assert resp.status_code == 409
    error = resp.json()["error"]
    assert error["code"] == "insufficient_stock"
    assert error["details"]["items"] == [{"sku": "B", "requested": 3, "available": 2}]
    assert stock_of(client, a) == 10 and stock_of(client, b) == 2
    assert sql("SELECT count(*) AS n FROM orders")[0]["n"] == 0
    assert sql("SELECT count(*) AS n FROM order_items")[0]["n"] == 0


def test_unknown_sku_rejected_without_changes(client, make_product, sql):
    a = make_product(sku="A", stock=10)
    resp = order(client, ("A", 1), ("NOPE", 1))
    assert resp.status_code == 422
    error = resp.json()["error"]
    assert error["code"] == "unknown_sku" and error["details"]["skus"] == ["NOPE"]
    assert stock_of(client, a) == 10
    assert sql("SELECT count(*) AS n FROM orders")[0]["n"] == 0


def test_duplicate_sku_in_order_rejected(client, make_product):
    a = make_product(sku="A", stock=10)
    resp = order(client, ("A", 1), ("A", 2))
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "duplicate_sku_in_order"
    assert stock_of(client, a) == 10


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"items": []},
        {"items": [{"sku": "A", "quantity": 0}]},
        {"items": [{"sku": "A", "quantity": -1}]},
        {"items": [{"sku": "A", "quantity": 1.5}]},
        {"items": [{"sku": "A", "quantity": "2"}]},
        {"items": [{"sku": "A"}]},
        {"items": [{"quantity": 1}]},
        {"items": [{"sku": "", "quantity": 1}]},
        {"items": "A"},
    ],
)
def test_order_validation(client, make_product, payload):
    make_product(sku="A")
    resp = client.post("/api/orders", json=payload)
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_error"


def test_cancel_returns_reserve(client, make_product):
    a = make_product(sku="A", stock=10)
    created = order(client, ("A", 4)).json()
    assert stock_of(client, a) == 6
    resp = client.post(f"/api/orders/{created['id']}/cancel")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "Cancelled" and body["cancelled_at"] is not None
    assert stock_of(client, a) == 10
    assert client.get(f"/api/orders/{created['id']}").json()["status"] == "Cancelled"


def test_repeated_cancel_does_not_change_stock(client, make_product):
    a = make_product(sku="A", stock=10)
    created = order(client, ("A", 4)).json()
    client.post(f"/api/orders/{created['id']}/cancel")
    again = client.post(f"/api/orders/{created['id']}/cancel")
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "order_not_reserved"
    assert stock_of(client, a) == 10


def test_order_and_cancel_not_found(client):
    assert client.get("/api/orders/123").status_code == 404
    resp = client.post("/api/orders/123/cancel")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "order_not_found"
    assert client.get("/api/orders/0").status_code == 422


def test_order_price_is_fixed_at_creation(client, make_product, sql):
    a = make_product(sku="A", price="10.00", stock=10)
    created = order(client, ("A", 2)).json()
    sql("UPDATE products SET price = %s WHERE id = %s", (Decimal("99.00"), a["id"]))
    fetched = client.get(f"/api/orders/{created['id']}").json()
    assert D(fetched["items"][0]["unit_price"]) == D("10.00")
    assert D(fetched["total"]) == D("20.00")
    cancelled = client.post(f"/api/orders/{created['id']}/cancel").json()
    assert D(cancelled["items"][0]["unit_price"]) == D("10.00")
    new_order = order(client, ("A", 1)).json()
    assert D(new_order["items"][0]["unit_price"]) == D("99.00")
