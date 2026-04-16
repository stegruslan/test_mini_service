from fastapi import FastAPI
from contextlib import asynccontextmanager
from services import storage
from routers import sales, analytics

tags_metadata = [
    {"name": "Sales", "description": "Загрузка и просмотр продаж"},
    {"name": "Analytics", "description": "Аналитика, агрегация, загрузка CSV"},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация БД при старте приложения."""
    await storage.init_db()
    yield


app = FastAPI(
    title="Sales Aggregator",
    description="REST API для загрузки, хранения и агрегации данных о продажах с маркетплейсов",
    version="1.0.0",
    lifespan=lifespan,
    openapi_tags=tags_metadata,
)

app.include_router(sales.router)
app.include_router(analytics.router)