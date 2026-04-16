import aiosqlite
from datetime import date
from typing import Optional
from schemas.sale import SaleCreate

DB_PATH = "sales.db"


async def init_db():
    """Создаёт таблицу sales и индексы при первом запуске. Вызывается на старте приложения."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id     TEXT NOT NULL,
                marketplace  TEXT NOT NULL,
                product_name TEXT NOT NULL,
                quantity     INTEGER NOT NULL,
                price        REAL NOT NULL,
                cost_price   REAL NOT NULL,
                status       TEXT NOT NULL,
                sold_at      TEXT NOT NULL
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_marketplace ON sales(marketplace)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_status ON sales(status)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_sold_at ON sales(sold_at)")
        await db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_order_id ON sales(order_id)")
        await db.commit()


async def insert_many(sales: list[SaleCreate]) -> int:
    """
    Batch-вставка списка продаж в БД.
    Возвращает количество добавленных записей.
    """
    rows = [
        (
            s.order_id, s.marketplace.value, s.product_name,
            s.quantity, s.price, s.cost_price,
            s.status.value, s.sold_at.isoformat()
        )
        for s in sales
    ]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executemany("""
            INSERT OR IGNORE INTO sales
                (order_id, marketplace, product_name, quantity, price, cost_price, status, sold_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, rows)
        await db.commit()
        return db.total_changes


async def get_filtered(
        marketplace: Optional[str] = None,
        status: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        page: int = 1,
        page_size: int = 20,
) -> tuple[int, list[dict]]:
    """
    Возвращает (total, items) — общее кол-во записей и страницу результатов.
    Поддерживает фильтрацию по маркетплейсу, статусу, диапазону дат и пагинацию.
    """
    conditions = []
    params = []

    if marketplace:
        conditions.append("marketplace = ?")
        params.append(marketplace)
    if status:
        conditions.append("status = ?")
        params.append(status)
    if date_from:
        conditions.append("sold_at >= ?")
        params.append(date_from.isoformat())
    if date_to:
        conditions.append("sold_at <= ?")
        params.append(date_to.isoformat())

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    offset = (page - 1) * page_size

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        count_row = await db.execute_fetchall(
            f"SELECT COUNT(*) as cnt FROM sales {where}", params
        )
        total = count_row[0]["cnt"]

        rows = await db.execute_fetchall(
            f"SELECT * FROM sales {where} ORDER BY sold_at DESC LIMIT ? OFFSET ?",
            params + [page_size, offset]
        )

    return total, [dict(r) for r in rows]


async def get_for_analytics(
        date_from: date,
        date_to: date,
        marketplace: Optional[str] = None,
) -> list[dict]:
    """
    Возвращает все записи за период для последующей агрегации через Pandas.
    Фильтрует по date_from, date_to и опционально по маркетплейсу.
    """
    conditions = ["sold_at >= ?", "sold_at <= ?"]
    params = [date_from.isoformat(), date_to.isoformat()]

    if marketplace:
        conditions.append("marketplace = ?")
        params.append(marketplace)

    where = "WHERE " + " AND ".join(conditions)

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = await db.execute_fetchall(
            f"SELECT * FROM sales {where}", params
        )

    return [dict(r) for r in rows]
