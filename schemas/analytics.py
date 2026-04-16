from pydantic import BaseModel, Field
from typing import Optional


class SummaryMetrics(BaseModel):
    total_revenue: float = Field(..., description="Выручка (price * quantity) для delivered")
    total_cost: float = Field(..., description="Себестоимость (cost_price * quantity) для delivered")
    gross_profit: float = Field(..., description="Валовая прибыль (revenue - cost)")
    margin_percent: float = Field(..., description="Маржинальность, %")
    total_orders: int = Field(..., description="Количество уникальных заказов")
    avg_order_value: float = Field(..., description="Средний чек")
    return_rate: float = Field(..., description="Доля возвратов, %")


class SummaryGroup(SummaryMetrics):
    group_key: Optional[str] = Field(None, description="Значение группировки (маркетплейс / дата / статус)")


class SummaryResponse(BaseModel):
    date_from: str
    date_to: str
    marketplace: Optional[str] = None
    group_by: Optional[str] = None
    data: list[SummaryGroup]


class SummaryUSDResponse(SummaryResponse):
    usd_rate: float = Field(..., description="Курс USD/RUB на момент запроса")


class TopProductItem(BaseModel):
    product_name: str
    total_revenue: float
    total_quantity: int
    total_profit: float
    total_orders: int


class TopProductsResponse(BaseModel):
    date_from: str
    date_to: str
    sort_by: str
    items: list[TopProductItem]


class UploadCSVResponse(BaseModel):
    loaded: int = Field(..., description="Количество успешно загруженных строк")
    errors: int = Field(..., description="Количество строк с ошибками")
    error_details: list[str] = Field(default_factory=list, description="Список ошибок с номерами строк")