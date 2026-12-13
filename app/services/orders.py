from .. import db, errors
from ..repositories import orders as repo
from ..repositories import products as products_repo

RESERVED = "Reserved"


def _build(order, items):
    lines = [{**item, "line_total": item["unit_price"] * item["quantity"]} for item in items]
    return {**order, "items": lines, "total": sum(line["line_total"] for line in lines)}


def create_order(items):
    skus = [sku for sku, _ in items]
    duplicates = sorted({sku for sku in skus if skus.count(sku) > 1})
    if duplicates:
        raise errors.DuplicateSkuInOrder(duplicates)
    requested = dict(items)

    with db.transaction() as conn:
        products = products_repo.lock_by_skus(conn, requested)
        by_sku = {p["sku"]: p for p in products}

        unknown = sorted(set(requested) - set(by_sku))
        if unknown:
            raise errors.UnknownSku(unknown)

        shortages = [
            {"sku": sku, "requested": requested[sku], "available": by_sku[sku]["stock"]}
            for sku in sorted(requested)
            if by_sku[sku]["stock"] < requested[sku]
        ]
        if shortages:
            raise errors.InsufficientStock(shortages)

        order = repo.insert_order(conn)
        for product in products:
            quantity = requested[product["sku"]]
            repo.insert_item(conn, order["id"], product["id"], quantity, product["price"])
            products_repo.adjust_stock(conn, product["id"], -quantity)
        return _build(order, repo.get_items(conn, order["id"]))


def get_order(order_id):
    with db.transaction() as conn:
        order = repo.get_order(conn, order_id)
        if order is None:
            raise errors.OrderNotFound(order_id)
        return _build(order, repo.get_items(conn, order_id))


def cancel_order(order_id):
    with db.transaction() as conn:
        order = repo.get_order(conn, order_id, for_update=True)
        if order is None:
            raise errors.OrderNotFound(order_id)
        if order["status"] != RESERVED:
            raise errors.OrderNotCancellable(order_id, order["status"])
        for line in repo.get_stock_lines(conn, order_id):
            products_repo.adjust_stock(conn, line["product_id"], line["quantity"])
        order = repo.mark_cancelled(conn, order_id)
        return _build(order, repo.get_items(conn, order_id))
