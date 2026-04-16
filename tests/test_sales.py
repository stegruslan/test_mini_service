import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from main import app
from services import storage

storage.DB_PATH = "test_sales.db"


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    """Создаёт тестовую БД перед каждым тестом и удаляет после."""
    await storage.init_db()
    yield
    import os
    os.remove(storage.DB_PATH)


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_post_sales(client):
    response = await client.post("/sales", json={"sales": [
        {
            "order_id": "ORD-001",
            "marketplace": "ozon",
            "product_name": "Кабель USB-C",
            "quantity": 3,
            "price": 450.0,
            "cost_price": 120.0,
            "status": "delivered",
            "sold_at": "2025-03-01",
        }
    ]})
    assert response.status_code == 200
    assert response.json()["added"] == 1


@pytest.mark.asyncio
async def test_post_sales_duplicate(client):
    """Повторная вставка того же order_id должна вернуть added=0."""
    payload = {"sales": [
        {
            "order_id": "ORD-001",
            "marketplace": "ozon",
            "product_name": "Кабель USB-C",
            "quantity": 3,
            "price": 450.0,
            "cost_price": 120.0,
            "status": "delivered",
            "sold_at": "2025-03-01",
        }
    ]}
    await client.post("/sales", json=payload)
    response = await client.post("/sales", json=payload)
    assert response.json()["added"] == 0


@pytest.mark.asyncio
async def test_post_sales_validation_error(client):
    """Невалидные данные должны вернуть 422."""
    response = await client.post("/sales", json={"sales": [
        {
            "order_id": "ORD-002",
            "marketplace": "amazon",  # недопустимый маркетплейс
            "product_name": "Test",
            "quantity": 1,
            "price": 100.0,
            "cost_price": 50.0,
            "status": "delivered",
            "sold_at": "2025-03-01",
        }
    ]})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_sales(client):
    await client.post("/sales", json={"sales": [
        {
            "order_id": "ORD-001",
            "marketplace": "ozon",
            "product_name": "Кабель USB-C",
            "quantity": 3,
            "price": 450.0,
            "cost_price": 120.0,
            "status": "delivered",
            "sold_at": "2025-03-01",
        }
    ]})
    response = await client.get("/sales")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1


@pytest.mark.asyncio
async def test_analytics_summary(client):
    await client.post("/sales", json={"sales": [
        {
            "order_id": "ORD-001",
            "marketplace": "ozon",
            "product_name": "Кабель USB-C",
            "quantity": 3,
            "price": 450.0,
            "cost_price": 120.0,
            "status": "delivered",
            "sold_at": "2025-03-01",
        }
    ]})
    response = await client.get(
        "/analytics/summary?date_from=2025-03-01&date_to=2025-03-31"
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 1
    assert data["data"][0]["total_revenue"] == 1350.0
    assert data["data"][0]["gross_profit"] == 990.0