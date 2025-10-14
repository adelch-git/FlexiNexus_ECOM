from __future__ import annotations

from typing import Dict, Optional

from .redis_cache import RedisCache
from ..config import get_settings


DEFAULT_RATES: Dict[str, float] = {
    "EUR": 1.0,
    "USD": 0.93,
    "GBP": 1.17,
    "JPY": 0.006,
    "CAD": 0.68,
}


def get_rate(currency: str, to_currency: str = "EUR") -> Optional[float]:
    cur = currency.upper()
    tgt = to_currency.upper()
    if cur == tgt:
        return 1.0
    settings = get_settings()
    if settings.redis_enabled:
        try:
            rc = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
            r_cur = rc.get(f"fx:rate:{cur}")
            r_tgt = rc.get(f"fx:rate:{tgt}")
            def _as_float(val):
                if not val:
                    return None
                if isinstance(val, bytes):
                    val = val.decode("utf-8")
                try:
                    return float(val)
                except Exception:
                    return None
            v_cur = _as_float(r_cur)
            v_tgt = _as_float(r_tgt)
            if v_cur and v_tgt:
                return v_tgt / v_cur
        except Exception:
            pass
    # Fallback defaults (EUR base)
    if cur in DEFAULT_RATES and tgt in DEFAULT_RATES:
        # rates given as EUR per 1 unit currency? we set values as EUR amount per 1 unit target; Convert to multiplier
        # We want amount * (DEFAULT_RATES[tgt] / DEFAULT_RATES[cur])
        return DEFAULT_RATES[tgt] / DEFAULT_RATES[cur]
    return None


def convert(amount: Optional[float], from_currency: Optional[str], to_currency: str = "EUR") -> Optional[float]:
    if amount is None or not from_currency:
        return amount
    rate = get_rate(from_currency, to_currency)
    if rate is None:
        return amount
    try:
        return round(float(amount) * rate, 2)
    except Exception:
        return amount


__all__ = ["convert", "get_rate"]

