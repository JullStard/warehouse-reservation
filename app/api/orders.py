from typing import Annotated

from fastapi import APIRouter, Path

from .. import schemas
from ..services import orders as service

router = APIRouter(tags=["orders"])
OrderId = Annotated[int, Path(ge=1, le=schemas.MAX_ID)]


@router.post("/orders", status_code=201, response_model=schemas.OrderOut)
def create_order(body: schemas.OrderCreate):
    return service.create_order([(item.sku, item.quantity) for item in body.items])


@router.get("/orders/{order_id}", response_model=schemas.OrderOut)
def get_order(order_id: OrderId):
    return service.get_order(order_id)


@router.post("/orders/{order_id}/cancel", response_model=schemas.OrderOut)
def cancel_order(order_id: OrderId):
    return service.cancel_order(order_id)
