from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from datetime import date
from typing import Optional
import pandas as pd
import io

from schemas.analytics import (
    SummaryResponse, SummaryUSDResponse, SummaryGroup,
    TopProductsResponse, TopProductItem, UploadCSVResponse
)
from schemas.sale import SaleCreate
from services import storage, aggregation, currency
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/summary", response_model=SummaryResponse)
async def get_summary(
        date_from: date = Query(..., examples=["2025-03-01"]),
        date_to: date = Query(..., examples=["2025-03-31"]),
        marketplace: Optional[str] = Query(None),
        group_by: Optional[str] = Query(None, pattern="^(marketplace|date|status)$"),
):
    """Агрегированные метрики за период с опциональной группировкой."""
    rows = await storage.get_for_analytics(date_from, date_to, marketplace)
    data = aggregation.calc_summary(rows, group_by)
    logger.info(f"GET /analytics/summary — период: {date_from} — {date_to}, групп: {len(data)}")
    return SummaryResponse(
        date_from=date_from.isoformat(),
        date_to=date_to.isoformat(),
        marketplace=marketplace,
        group_by=group_by,
        data=[SummaryGroup(**item) for item in data],
    )


@router.get("/summary-usd", response_model=SummaryUSDResponse)
async def get_summary_usd(
        date_from: date = Query(..., examples=["2025-03-01"]),
        date_to: date = Query(..., examples=["2025-03-31"]),
        marketplace: Optional[str] = Query(None),
        group_by: Optional[str] = Query(None, pattern="^(marketplace|date|status)$"),
):
    """Те же метрики что и /summary, но все денежные значения конвертированы в USD."""
    try:
        rate = await currency.get_usd_rate()
        logger.info(f"GET /analytics/summary-usd — курс USD: {rate}")
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    rows = await storage.get_for_analytics(date_from, date_to, marketplace)
    data = aggregation.calc_summary(rows, group_by)

    for item in data:
        item["total_revenue"] = round(item["total_revenue"] / rate, 2)
        item["total_cost"] = round(item["total_cost"] / rate, 2)
        item["gross_profit"] = round(item["gross_profit"] / rate, 2)
        item["avg_order_value"] = round(item["avg_order_value"] / rate, 2)

    return SummaryUSDResponse(
        date_from=date_from.isoformat(),
        date_to=date_to.isoformat(),
        marketplace=marketplace,
        group_by=group_by,
        usd_rate=rate,
        data=[SummaryGroup(**item) for item in data],
    )


@router.get("/top-products", response_model=TopProductsResponse)
async def get_top_products(
        date_from: date = Query(..., examples=["2025-03-01"]),
        date_to: date = Query(..., examples=["2025-03-31"]),
        sort_by: str = Query("revenue", pattern="^(revenue|quantity|profit)$"),
        limit: int = Query(10, ge=1, le=100),
):
    """Топ товаров за период, сортировка по revenue / quantity / profit."""
    rows = await storage.get_for_analytics(date_from, date_to)
    data = aggregation.calc_top_products(rows, sort_by, limit)
    logger.info(f"GET /analytics/top-products — топ {limit}, сортировка: {sort_by}")
    return TopProductsResponse(
        date_from=date_from.isoformat(),
        date_to=date_to.isoformat(),
        sort_by=sort_by,
        items=[TopProductItem(**item) for item in data],
    )


@router.post("/upload-csv", response_model=UploadCSVResponse)
async def upload_csv(file: UploadFile = File(...)):
    """Загрузка продаж из CSV-файла. Валидирует каждую строку и возвращает статистику."""
    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Не удалось прочитать CSV: {e}")

    valid_sales = []
    error_details = []

    for i, row in df.iterrows():
        line = i + 2  # +2 потому что i с 0, плюс заголовок
        try:
            sale = SaleCreate(**row.to_dict())
            valid_sales.append(sale)
        except Exception as e:
            error_details.append(f"Строка {line}: {e}")

    if valid_sales:
        await storage.insert_many(valid_sales)
        logger.info(f"POST /analytics/upload-csv — загружено: {len(valid_sales)}, ошибок: {len(error_details)}")

    return UploadCSVResponse(
        loaded=len(valid_sales),
        errors=len(error_details),
        error_details=error_details,
    )
