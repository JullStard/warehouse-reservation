import psycopg.errors

from .. import db, errors
from ..repositories import products as repo


def create_product(sku, name, price, stock):
    try:
        with db.transaction() as conn:
            return repo.insert(conn, sku, name, price, stock)
    except psycopg.errors.UniqueViolation:
        raise errors.SkuAlreadyExists(sku) from None


def get_product(product_id):
    with db.transaction() as conn:
        product = repo.get(conn, product_id)
    if product is None:
        raise errors.ProductNotFound(product_id)
    return product


def list_products(page, page_size, search):
    with db.transaction() as conn:
        items, total = repo.search(conn, search, page_size, (page - 1) * page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


def change_stock(product_id, delta=None, stock=None):
    with db.transaction() as conn:
        if delta is not None:
            product = repo.add_stock_checked(conn, product_id, delta)
        else:
            product = repo.set_stock(conn, product_id, stock)
        if product is None:
            if repo.get(conn, product_id) is None:
                raise errors.ProductNotFound(product_id)
            raise errors.StockWouldBeNegative(product_id)
        return product
