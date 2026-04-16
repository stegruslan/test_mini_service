from fastapi import APIRouter, HTTPException, Query
from datetime import date
from typing import Optional
from schemas.sale import SaleBatchCreate, SaleBatchResponse, SaleListResponse, SaleInDB
from services import storage
from logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/sales", tags=["Sales"])


@router.post("", response_model=SaleBatchResponse)
async def create_sales(batch: SaleBatchCreate):
    """Batch-добавление одной или нескольких продаж."""
    added = await storage.insert_many(batch.sales)
    logger.info(f"POST /sales — добавлено записей: {added}")
    return SaleBatchResponse(added=added)


@router.get("", response_model=SaleListResponse)
async def list_sales(
        marketplace: Optional[str] = Query(None),
        status: Optional[str] = Query(None),
        date_from: Optional[date] = Query(None),
        date_to: Optional[date] = Query(None),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
):
    """Список продаж с фильтрацией и пагинацией."""
    total, items = await storage.get_filtered(
        marketplace=marketplace,
        status=status,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    logger.info(f"GET /sales — найдено записей: {total}, страница: {page}")
    return SaleListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[SaleInDB(**item) for item in items],
    )
