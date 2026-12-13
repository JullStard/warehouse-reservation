COLUMNS = "id, sku, name, price, stock, created_at"


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def insert(conn, sku, name, price, stock):
    return conn.execute(
        f"INSERT INTO products (sku, name, price, stock) VALUES (%s, %s, %s, %s) "
        f"RETURNING {COLUMNS}",
        (sku, name, price, stock),
    ).fetchone()


def get(conn, product_id):
    return conn.execute(
        f"SELECT {COLUMNS} FROM products WHERE id = %s", (product_id,)
    ).fetchone()


def search(conn, text, limit, offset):
    where, params = "", []
    if text:
        pattern = "%" + _escape_like(text) + "%"
        where = "WHERE name ILIKE %s OR sku ILIKE %s"
        params = [pattern, pattern]
    total = conn.execute(
        f"SELECT count(*) AS n FROM products {where}", params
    ).fetchone()["n"]
    rows = conn.execute(
        f"SELECT {COLUMNS} FROM products {where} ORDER BY id LIMIT %s OFFSET %s",
        [*params, limit, offset],
    ).fetchall()
    return rows, total


def lock_by_skus(conn, skus):
    # Блокировки всегда берутся в порядке id - это исключает взаимные блокировки.
    return conn.execute(
        f"SELECT {COLUMNS} FROM products WHERE sku = ANY(%s) ORDER BY id FOR UPDATE",
        (list(skus),),
    ).fetchall()


def add_stock_checked(conn, product_id, delta):
    return conn.execute(
        f"UPDATE products SET stock = stock + %s "
        f"WHERE id = %s AND stock + %s >= 0 RETURNING {COLUMNS}",
        (delta, product_id, delta),
    ).fetchone()


def set_stock(conn, product_id, stock):
    return conn.execute(
        f"UPDATE products SET stock = %s WHERE id = %s RETURNING {COLUMNS}",
        (stock, product_id),
    ).fetchone()


def adjust_stock(conn, product_id, delta):
    conn.execute(
        "UPDATE products SET stock = stock + %s WHERE id = %s", (delta, product_id)
    )
