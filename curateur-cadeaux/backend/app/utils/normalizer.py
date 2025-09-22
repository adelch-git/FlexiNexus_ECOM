from __future__ import annotations

import re
import unicodedata
from typing import Optional, Tuple


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def normalize_text(text: str) -> str:
    return strip_accents(text).lower().strip()


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def canonicalize_language(lang: Optional[str]) -> Optional[str]:
    if not lang:
        return None
    l = lang.lower()
    if l.startswith("fr"):
        return "fr"
    if l.startswith("en"):
        return "en"
    if l.startswith("de"):
        return "de"
    if l.startswith("es"):
        return "es"
    return l.split("-")[0]


def normalize_currency(symbol_or_code: Optional[str]) -> Optional[str]:
    if not symbol_or_code:
        return None
    s = symbol_or_code.strip().upper()
    if s in {"€", "EUR"}:
        return "EUR"
    if s in {"$", "USD", "US$"}:
        return "USD"
    if s in {"GBP", "£"}:
        return "GBP"
    return s


def parse_budget(text: str) -> Tuple[Optional[float], Optional[float], Optional[str]]:
    """Parse rough budget ranges from text.

    Returns (budget_min, budget_max, currency)
    Supports patterns like:
    - "moins de 30€", "under 30$", "< 30 EUR"
    - "plus de 50€", "over 50 usd", "> 50"
    - "budget 40€" (interpreted as max)
    """
    if not text:
        return None, None, None

    t = normalize_text(text)

    # currency detection (symbol or code)
    currency: Optional[str] = None
    if "€" in text or "eur" in t:
        currency = "EUR"
    elif "$" in text or "usd" in t:
        currency = "USD"
    elif "gbp" in t or "£" in text:
        currency = "GBP"

    # Detect comparators
    less_patterns = [r"moins de", r"under", r"<=", r"<"]
    more_patterns = [r"plus de", r"over", r">=", r">"]

    # Number + optional currency token after
    m = re.search(r"(\d+(?:[\.,]\d{1,2})?)\s*([€$£]|eur|usd|gbp)?", t)
    if not m:
        return None, None, currency

    # normalize decimal separator
    value = float(m.group(1).replace(",", "."))
    token = m.group(2)
    if token and not currency:
        currency = normalize_currency(token)

    # Decide min/max
    if any(pat in t for pat in less_patterns):
        return None, value, currency
    if any(pat in t for pat in more_patterns):
        return value, None, currency

    # Default: treat lone number as max budget
    return None, value, currency


def slugify(text: str) -> str:
    t = normalize_text(text)
    t = re.sub(r"[^a-z0-9\s-]", "", t)
    t = re.sub(r"\s+", "-", t)
    t = re.sub(r"-+", "-", t)
    return t.strip("-")

