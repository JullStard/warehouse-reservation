class AppError(Exception):
    status_code = 400
    code = "error"

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details


class ProductNotFound(AppError):
    status_code = 404
    code = "product_not_found"

    def __init__(self, product_id: int):
        super().__init__(f"Товар {product_id} не найден")


class OrderNotFound(AppError):
    status_code = 404
    code = "order_not_found"

    def __init__(self, order_id: int):
        super().__init__(f"Заказ {order_id} не найден")


class SkuAlreadyExists(AppError):
    status_code = 409
    code = "sku_already_exists"

    def __init__(self, sku: str):
        super().__init__(f"Товар с SKU '{sku}' уже существует")


class StockWouldBeNegative(AppError):
    status_code = 409
    code = "stock_would_be_negative"

    def __init__(self, product_id: int):
        super().__init__(f"Остаток товара {product_id} не может стать отрицательным")


class DuplicateSkuInOrder(AppError):
    status_code = 422
    code = "duplicate_sku_in_order"

    def __init__(self, skus: list[str]):
        super().__init__(
            "SKU в заказе должны быть уникальны: объедините позиции с одинаковым SKU",
            {"skus": skus},
        )


class UnknownSku(AppError):
    status_code = 422
    code = "unknown_sku"

    def __init__(self, skus: list[str]):
        super().__init__("В заказе есть неизвестные SKU", {"skus": skus})


class InsufficientStock(AppError):
    status_code = 409
    code = "insufficient_stock"

    def __init__(self, shortages: list[dict]):
        super().__init__(
            "Недостаточно товара на складе, заказ не создан", {"items": shortages}
        )


class OrderNotCancellable(AppError):
    status_code = 409
    code = "order_not_reserved"

    def __init__(self, order_id: int, status: str):
        super().__init__(
            f"Заказ {order_id} нельзя отменить: текущий статус {status}",
            {"status": status},
        )
