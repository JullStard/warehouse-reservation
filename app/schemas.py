from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_ID = 2**63 - 1
MAX_STOCK = 1_000_000_000
MAX_QUANTITY = 1_000_000

Money = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Stock = Annotated[int, Field(strict=True, ge=0, le=MAX_STOCK)]
Quantity = Annotated[int, Field(strict=True, gt=0, le=MAX_QUANTITY)]
Delta = Annotated[int, Field(strict=True, ge=-MAX_STOCK, le=MAX_STOCK)]


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    price: Money
    stock: Stock


class StockPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delta: Delta | None = None
    stock: Stock | None = None

    @model_validator(mode="after")
    def exactly_one(self):
        if (self.delta is None) == (self.stock is None):
            raise ValueError("укажите ровно одно из полей: delta или stock")
        return self


class OrderItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    sku: str = Field(min_length=1, max_length=64)
    quantity: Quantity


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[OrderItemIn] = Field(min_length=1, max_length=100)


class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    price: Decimal
    stock: int
    created_at: datetime


class ProductList(BaseModel):
    items: list[ProductOut]
    total: int
    page: int
    page_size: int


class OrderItemOut(BaseModel):
    product_id: int
    sku: str
    name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class OrderOut(BaseModel):
    id: int
    status: str
    created_at: datetime
    cancelled_at: datetime | None
    total: Decimal
    items: list[OrderItemOut]
