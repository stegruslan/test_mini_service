import httpx
from datetime import datetime

CBR_URL = "https://www.cbr-xml-daily.ru/daily_json.js"

_cache: dict = {
    "rate": None,
    "updated_at": None,
}
CACHE_TTL_SECONDS = 3600


async def get_usd_rate() -> float:
    """
    Возвращает курс USD/RUB из API ЦБ РФ.
    Кэширует результат на 1 час.
    Бросает RuntimeError с понятным сообщением если API недоступен.
    """
    now = datetime.now()

    if (
        _cache["rate"] is not None
        and _cache["updated_at"] is not None
        and (now - _cache["updated_at"]).seconds < CACHE_TTL_SECONDS
    ):
        return _cache["rate"]

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(CBR_URL)
            response.raise_for_status()
            data = response.json()
            rate = data["Valute"]["USD"]["Value"]
    except Exception as e:
        raise RuntimeError(f"Не удалось получить курс USD от ЦБ РФ: {e}")

    _cache["rate"] = rate
    _cache["updated_at"] = now

    return rate