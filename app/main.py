from fastapi import FastAPI

from .api import handlers, orders, products


def create_app() -> FastAPI:
    app = FastAPI(title="Склад с резервированием товаров", version="1.0.0")
    handlers.register(app)
    app.include_router(products.router, prefix="/api")
    app.include_router(orders.router, prefix="/api")
    return app


app = create_app()
