from typing import Annotated

from fastapi import APIRouter, Path, Query

from .. import schemas
from ..services import products as service

router = APIRouter(tags=["products"])
ProductId = Annotated[int, Path(ge=1, le=schemas.MAX_ID)]


@router.post("/products", status_code=201, response_model=schemas.ProductOut)
def create_product(body: schemas.ProductCreate):
    return service.create_product(body.sku, body.name, body.price, body.stock)


@router.get("/products", response_model=schemas.ProductList)
def list_products(
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=100)] = None,
):
    return service.list_products(page, page_size, (search or "").strip() or None)


@router.get("/products/{product_id}", response_model=schemas.ProductOut)
def get_product(product_id: ProductId):
    return service.get_product(product_id)


@router.patch("/products/{product_id}/stock", response_model=schemas.ProductOut)
def change_stock(product_id: ProductId, body: schemas.StockPatch):
    return service.change_stock(product_id, delta=body.delta, stock=body.stock)
