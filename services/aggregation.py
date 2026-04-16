import pandas as pd
from typing import Optional


def calc_summary(rows: list[dict], group_by: Optional[str] = None) -> list[dict]:
    """
    Считает агрегированные метрики по списку строк из БД.
    Если group_by задан — группирует по полю (marketplace / date / status).
    Возвращает список словарей с метриками для каждой группы.
    """
    df = pd.DataFrame(rows)
    if df.empty:
        return []

    df["sold_at"] = pd.to_datetime(df["sold_at"])
    df["revenue"] = df["price"] * df["quantity"]
    df["cost"] = df["cost_price"] * df["quantity"]

    if group_by == "date":
        df["group_key"] = df["sold_at"].dt.date.astype(str)
    elif group_by in ("marketplace", "status"):
        df["group_key"] = df[group_by]
    else:
        df["group_key"] = "total"

    results = []
    for key, group in df.groupby("group_key"):
        delivered = group[group["status"] == "delivered"]
        returned = group[group["status"] == "returned"]

        total_revenue = delivered["revenue"].sum()
        total_cost = delivered["cost"].sum()
        gross_profit = total_revenue - total_cost
        margin_percent = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0
        total_orders = group["order_id"].nunique()
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
        delivered_count = len(delivered)
        returned_count = len(returned)
        return_rate = (
            returned_count / (delivered_count + returned_count) * 100
            if (delivered_count + returned_count) > 0 else 0
        )

        results.append({
            "group_key": str(key) if group_by else None,
            "total_revenue": round(total_revenue, 2),
            "total_cost": round(total_cost, 2),
            "gross_profit": round(gross_profit, 2),
            "margin_percent": round(margin_percent, 2),
            "total_orders": total_orders,
            "avg_order_value": round(avg_order_value, 2),
            "return_rate": round(return_rate, 2),
        })

    return results


def calc_top_products(rows: list[dict], sort_by: str = "revenue", limit: int = 10) -> list[dict]:
    """
    Возвращает топ товаров за период.
    sort_by: revenue | quantity | profit
    """
    df = pd.DataFrame(rows)
    if df.empty:
        return []

    df["revenue"] = df["price"] * df["quantity"]
    df["cost"] = df["cost_price"] * df["quantity"]
    df["profit"] = df["revenue"] - df["cost"]

    delivered = df[df["status"] == "delivered"]

    grouped = delivered.groupby("product_name").agg(
        total_revenue=("revenue", "sum"),
        total_quantity=("quantity", "sum"),
        total_profit=("profit", "sum"),
        total_orders=("order_id", "nunique"),
    ).reset_index()

    sort_col = {"revenue": "total_revenue", "quantity": "total_quantity", "profit": "total_profit"}
    grouped = grouped.sort_values(sort_col[sort_by], ascending=False).head(limit)

    grouped["total_revenue"] = grouped["total_revenue"].round(2)
    grouped["total_profit"] = grouped["total_profit"].round(2)

    return grouped.to_dict(orient="records")