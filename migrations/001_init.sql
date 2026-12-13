CREATE TABLE products (
    id         BIGSERIAL PRIMARY KEY,
    sku        TEXT        NOT NULL CONSTRAINT products_sku_key UNIQUE,
    name       TEXT        NOT NULL CHECK (length(btrim(name)) > 0),
    price      NUMERIC(12, 2) NOT NULL CHECK (price > 0),
    stock      BIGINT      NOT NULL CHECK (stock >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE orders (
    id           BIGSERIAL PRIMARY KEY,
    status       TEXT        NOT NULL CHECK (status IN ('Reserved', 'Cancelled')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    cancelled_at TIMESTAMPTZ
);

CREATE TABLE order_items (
    id         BIGSERIAL PRIMARY KEY,
    order_id   BIGINT  NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
    product_id BIGINT  NOT NULL REFERENCES products (id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price > 0),
    UNIQUE (order_id, product_id)
);

CREATE INDEX order_items_order_id_idx ON order_items (order_id);
