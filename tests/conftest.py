import itertools
import os

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row

from app import migrate
from app.main import create_app


@pytest.fixture(scope="session", autouse=True)
def database():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.exit("Не задан TEST_DATABASE_URL (см. README, шаг 'База данных')", 2)
    if not conninfo_to_dict(url).get("dbname", "").endswith("_test"):
        pytest.exit("Имя тестовой БД должно заканчиваться на _test", 2)
    os.environ["DATABASE_URL"] = url
    try:
        migrate.apply_migrations(url)
    except psycopg.OperationalError as exc:
        pytest.exit(f"Не удалось подключиться к PostgreSQL: {exc}", 2)
    return url


@pytest.fixture(autouse=True)
def clean_db(database):
    with psycopg.connect(database, autocommit=True) as conn:
        conn.execute("TRUNCATE order_items, orders, products RESTART IDENTITY CASCADE")


@pytest.fixture
def sql(database):
    def run(query, params=()):
        with psycopg.connect(database, row_factory=dict_row, autocommit=True) as conn:
            cur = conn.execute(query, params)
            return cur.fetchall() if cur.description else []

    return run


@pytest.fixture
def client(database):
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture
def make_product(client):
    counter = itertools.count(1)

    def make(sku=None, name="Товар", price="10.00", stock=10):
        sku = sku or f"SKU-{next(counter)}"
        resp = client.post(
            "/api/products",
            json={"sku": sku, "name": name, "price": price, "stock": stock},
        )
        assert resp.status_code == 201, resp.text
        return resp.json()

    return make
