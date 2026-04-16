from datetime import date
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class Marketplace(str, Enum):
    ozon = "ozon"
    wildberries = "wildberries"
    yandex_market = "yandex_market"


class SaleStatus(str, Enum):
    delivered = "delivered"
    returned = "returned"
    cancelled = "cancelled"


class SaleCreate(BaseModel):
    order_id: str = Field(..., min_length=1, description="Уникальный идентификатор заказа")
    marketplace: Marketplace = Field(..., description="Маркетплейс: ozon, wildberries, yandex_market")
    product_name: str = Field(..., min_length=1, description="Название товара")
    quantity: int = Field(..., ge=1, description="Количество (минимум 1)")
    price: float = Field(..., gt=0, description="Цена за штуку в рублях (больше 0)")
    cost_price: float = Field(..., gt=0, description="Себестоимость за штуку в рублях (больше 0)")
    status: SaleStatus = Field(..., description="Статус: delivered, returned, cancelled")
    sold_at: date = Field(..., description="Дата продажи в формате YYYY-MM-DD")

    @field_validator("sold_at")
    @classmethod
    def sold_at_not_in_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError(f"Дата продажи не может быть в будущем: {v}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "order_id": "ORD-001",
                "marketplace": "ozon",
                "product_name": "Кабель USB-C",
                "quantity": 3,
                "price": 450.00,
                "cost_price": 120.00,
                "status": "delivered",
                "sold_at": "2025-03-15",
            }
        }
    }


class SaleInDB(SaleCreate):
    """Модель продажи как она хранится в БД (с внутренним id)"""
    id: int

    model_config = {"from_attributes": True}


class SaleBatchCreate(BaseModel):
    sales: list[SaleCreate] = Field(..., min_length=1, description="Список продаж для добавления")


class SaleBatchResponse(BaseModel):
    added: int = Field(..., description="Количество добавленных записей")


class SaleListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[SaleInDB]