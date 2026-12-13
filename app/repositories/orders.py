ORDER_COLUMNS = "id, status, created_at, cancelled_at"


def insert_order(conn):
    return conn.execute(
        f"INSERT INTO orders (status) VALUES ('Reserved') RETURNING {ORDER_COLUMNS}"
    ).fetchone()


def insert_item(conn, order_id, product_id, quantity, unit_price):
    conn.execute(
        "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
        "VALUES (%s, %s, %s, %s)",
        (order_id, product_id, quantity, unit_price),
    )


def get_order(conn, order_id, for_update=False):
    sql = f"SELECT {ORDER_COLUMNS} FROM orders WHERE id = %s"
    if for_update:
        sql += " FOR UPDATE"
    return conn.execute(sql, (order_id,)).fetchone()


def get_items(conn, order_id):
    return conn.execute(
        "SELECT oi.product_id, p.sku, p.name, oi.quantity, oi.unit_price "
        "FROM order_items oi JOIN products p ON p.id = oi.product_id "
        "WHERE oi.order_id = %s ORDER BY oi.id",
        (order_id,),
    ).fetchall()


def get_stock_lines(conn, order_id):
    return conn.execute(
        "SELECT product_id, quantity FROM order_items "
        "WHERE order_id = %s ORDER BY product_id",
        (order_id,),
    ).fetchall()


def mark_cancelled(conn, order_id):
    return conn.execute(
        f"UPDATE orders SET status = 'Cancelled', cancelled_at = now() "
        f"WHERE id = %s RETURNING {ORDER_COLUMNS}",
        (order_id,),
    ).fetchone()
