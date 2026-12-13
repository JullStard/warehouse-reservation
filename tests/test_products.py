from decimal import Decimal

import pytest


def test_create_product(client):
    resp = client.post(
        "/api/products",
        json={"sku": " A-1 ", "name": "Мышь", "price": "19.90", "stock": 5},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["sku"] == "A-1"
    assert body["name"] == "Мышь"
    assert Decimal(str(body["price"])) == Decimal("19.90")
    assert body["stock"] == 5
    assert body["id"] >= 1 and body["created_at"]


def test_create_product_with_zero_stock(client):
    resp = client.post(
        "/api/products", json={"sku": "Z", "name": "Пусто", "price": 1, "stock": 0}
    )
    assert resp.status_code == 201
    assert resp.json()["stock"] == 0


def test_duplicate_sku_rejected(client, make_product):
    make_product(sku="DUP")
    resp = client.post(
        "/api/products", json={"sku": "DUP", "name": "Другой", "price": "5", "stock": 1}
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "sku_already_exists"
    listing = client.get("/api/products").json()
    assert listing["total"] == 1


def test_sku_is_compared_after_trim(client, make_product):
    make_product(sku="TRIM")
    resp = client.post(
        "/api/products", json={"sku": "  TRIM  ", "name": "x", "price": "5", "stock": 1}
    )
    assert resp.status_code == 409


VALID = {"sku": "V-1", "name": "Товар", "price": "10.00", "stock": 1}


@pytest.mark.parametrize(
    "patch",
    [
        {"price": 0},
        {"price": -1},
        {"price": "abc"},
        {"price": "10.999"},
        {"price": None},
        {"name": ""},
        {"name": "   "},
        {"sku": ""},
        {"sku": "x" * 65},
        {"stock": -1},
        {"stock": 1.5},
        {"stock": "5"},
        {"stock": True},
        {"unexpected": 1},
    ],
)
def test_product_validation(client, patch):
    resp = client.post("/api/products", json={**VALID, **patch})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("missing", ["sku", "name", "price", "stock"])
def test_product_missing_field(client, missing):
    payload = {k: v for k, v in VALID.items() if k != missing}
    assert client.post("/api/products", json=payload).status_code == 422


def test_get_product(client, make_product):
    created = make_product(sku="G-1", name="Клавиатура")
    resp = client.get(f"/api/products/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["sku"] == "G-1"


def test_get_product_not_found(client):
    resp = client.get("/api/products/999")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "product_not_found"


@pytest.mark.parametrize("bad_id", ["0", "-1", "abc", "99999999999999999999"])
def test_get_product_bad_id(client, bad_id):
    assert client.get(f"/api/products/{bad_id}").status_code == 422


def test_pagination(client, make_product):
    for i in range(5):
        make_product(name=f"Item {i}")
    page1 = client.get("/api/products", params={"page": 1, "page_size": 2}).json()
    page3 = client.get("/api/products", params={"page": 3, "page_size": 2}).json()
    page9 = client.get("/api/products", params={"page": 9, "page_size": 2}).json()
    assert [page1["total"], len(page1["items"])] == [5, 2]
    assert len(page3["items"]) == 1
    assert page9["items"] == [] and page9["total"] == 5
    ids = [p["id"] for p in page1["items"]]
    assert ids == sorted(ids)


@pytest.mark.parametrize(
    "params", [{"page": 0}, {"page_size": 0}, {"page_size": 101}, {"page": "x"}]
)
def test_pagination_validation(client, params):
    assert client.get("/api/products", params=params).status_code == 422


def test_search_by_name_and_sku_case_insensitive(client, make_product):
    make_product(sku="MOUSE-1", name="Wireless Mouse")
    make_product(sku="KB-1", name="Keyboard")
    by_name = client.get("/api/products", params={"search": "mouse"}).json()
    by_sku = client.get("/api/products", params={"search": "kb-"}).json()
    assert [p["sku"] for p in by_name["items"]] == ["MOUSE-1"]
    assert [p["sku"] for p in by_sku["items"]] == ["KB-1"]


def test_search_treats_wildcards_literally(client, make_product):
    make_product(sku="A-1", name="100% cotton shirt")
    make_product(sku="A-2", name="Plain shirt")
    found = client.get("/api/products", params={"search": "%"}).json()
    assert [p["sku"] for p in found["items"]] == ["A-1"]


def test_search_is_safe_against_sql_injection(client, make_product, sql):
    make_product()
    evil = "'; DROP TABLE products; --"
    resp = client.get("/api/products", params={"search": evil})
    assert resp.status_code == 200 and resp.json()["total"] == 0
    assert sql("SELECT count(*) AS n FROM products")[0]["n"] == 1


def test_stock_delta_up_and_down(client, make_product):
    pid = make_product(stock=5)["id"]
    up = client.patch(f"/api/products/{pid}/stock", json={"delta": 7})
    down = client.patch(f"/api/products/{pid}/stock", json={"delta": -12})
    assert up.json()["stock"] == 12
    assert down.status_code == 200 and down.json()["stock"] == 0


def test_stock_cannot_go_negative(client, make_product):
    pid = make_product(stock=3)["id"]
    resp = client.patch(f"/api/products/{pid}/stock", json={"delta": -4})
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "stock_would_be_negative"
    assert client.get(f"/api/products/{pid}").json()["stock"] == 3


def test_stock_set_absolute(client, make_product):
    pid = make_product(stock=3)["id"]
    resp = client.patch(f"/api/products/{pid}/stock", json={"stock": 42})
    assert resp.json()["stock"] == 42


@pytest.mark.parametrize(
    "body", [{}, {"delta": 1, "stock": 1}, {"stock": -1}, {"delta": "1"}, {"delta": 1.5}]
)
def test_stock_patch_validation(client, make_product, body):
    pid = make_product()["id"]
    assert client.patch(f"/api/products/{pid}/stock", json=body).status_code == 422


def test_stock_patch_unknown_product(client):
    assert client.patch("/api/products/777/stock", json={"delta": 1}).status_code == 404
    assert client.patch("/api/products/777/stock", json={"stock": 1}).status_code == 404


def test_unknown_route_and_method(client):
    missing = client.get("/api/nothing")
    wrong = client.delete("/api/products")
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "http_error"
    assert wrong.status_code == 405
