from __future__ import annotations

from typing import Iterable, List, Optional

from ..utils.normalizer import normalize_text

_STOP_FR = {
    "le",
    "la",
    "les",
    "un",
    "une",
    "des",
    "pour",
    "qui",
    "de",
    "du",
    "et",
    "ou",
    "je",
    "ma",
    "mon",
    "mes",
    "moi",
    "avec",
    "sur",
    "dans",
}
_STOP_EN = {
    "the",
    "a",
    "an",
    "for",
    "who",
    "and",
    "or",
    "to",
    "my",
    "me",
    "with",
    "on",
    "in",
}


def _dedup(seq: Iterable[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for s in seq:
        if not s:
            continue
        term = s.strip()
        if term and term not in seen:
            seen.add(term)
            out.append(term)
    return out


def _tokenize(text: str, language: str) -> List[str]:
    if not text:
        return []
    normalized = normalize_text(text)
    tokens = [p for p in normalized.replace(",", " ").replace(";", " ").split() if p]
    stop = _STOP_FR if language.startswith("fr") else _STOP_EN
    return [tok for tok in tokens if tok not in stop and len(tok) > 1]


def build_search_keywords(
    query: Optional[str],
    include: Optional[Iterable[str]] = None,
    language: str = "fr",
    max_terms: int = 12,
    exclude: Optional[Iterable[str]] = None,
) -> List[str]:
    terms: List[str] = []
    if include:
        terms.extend(str(t).strip() for t in include)
    terms.extend(_tokenize(query or "", language))

    excludes = {str(e).lower() for e in (exclude or [])}
    if excludes:
        terms = [t for t in terms if t.lower() not in excludes]

    return _dedup(terms)[:max_terms]


__all__ = ["build_search_keywords"]
