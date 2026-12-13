import threading
from concurrent.futures import ThreadPoolExecutor

import psycopg.errors
import pytest

from app import errors
from app.services import orders, products


def run_parallel(count, func):
    barrier = threading.Barrier(count)

    def task(index):
        barrier.wait(timeout=15)
        try:
            return True, func(index)
        except Exception as exc:
            return False, exc

    with ThreadPoolExecutor(max_workers=count) as pool:
        return list(pool.map(task, range(count)))


def stock(product):
    return products.get_product(product["id"])["stock"]


def test_last_unit_goes_to_exactly_one_order(sql):
    item = products.create_product("LAST", "Последняя", "10.00", 1)
    results = run_parallel(10, lambda i: orders.create_order([("LAST", 1)]))
    ok = [r for r in results if r[0]]
    failed = [r[1] for r in results if not r[0]]
    assert len(ok) == 1
    assert len(failed) == 9
    assert all(isinstance(e, errors.InsufficientStock) for e in failed)
    assert stock(item) == 0
    assert sql("SELECT count(*) AS n FROM orders")[0]["n"] == 1


def test_stock_is_never_oversold(sql):
    item = products.create_product("LIM", "Лимит", "5.00", 5)
    results = run_parallel(20, lambda i: orders.create_order([("LIM", 1)]))
    assert sum(1 for r in results if r[0]) == 5
    assert stock(item) == 0
    reserved = sql("SELECT coalesce(sum(quantity), 0) AS q FROM order_items")[0]["q"]
    assert reserved == 5


def test_opposite_item_order_does_not_deadlock():
    a = products.create_product("A", "A", "1.00", 50)
    b = products.create_product("B", "B", "1.00", 50)

    def place(i):
        items = [("A", 1), ("B", 1)] if i % 2 == 0 else [("B", 1), ("A", 1)]
        return orders.create_order(items)

    results = run_parallel(20, place)
    assert all(ok for ok, _ in results), [r for r in results if not r[0]]
    assert stock(a) == 30 and stock(b) == 30


def test_parallel_cancel_restores_stock_once():
    item = products.create_product("C", "C", "1.00", 10)
    created = orders.create_order([("C", 3)])
    assert stock(item) == 7
    results = run_parallel(5, lambda i: orders.cancel_order(created["id"]))
    assert sum(1 for r in results if r[0]) == 1
    failed = [r[1] for r in results if not r[0]]
    assert all(isinstance(e, errors.OrderNotCancellable) for e in failed)
    assert stock(item) == 10


def test_parallel_stock_decrements_stop_at_zero():
    item = products.create_product("S", "S", "1.00", 5)
    results = run_parallel(10, lambda i: products.change_stock(item["id"], delta=-1))
    assert sum(1 for r in results if r[0]) == 5
    failed = [r[1] for r in results if not r[0]]
    assert all(isinstance(e, errors.StockWouldBeNegative) for e in failed)
    assert stock(item) == 0


def test_database_check_constraint_is_last_line_of_defence(sql):
    item = products.create_product("CHK", "CHK", "1.00", 1)
    with pytest.raises(psycopg.errors.CheckViolation):
        sql("UPDATE products SET stock = -1 WHERE id = %s", (item["id"],))
