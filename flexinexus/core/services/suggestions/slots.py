from __future__ import annotations

import asyncio
import time
from typing import Any, Dict, Optional, Tuple, Callable

from flexinexus.core.config import Settings
from flexinexus.core.models.slots import SuggestionRequest, SlotResponse
from ..llm_client import LLMClient


LLMMetricsCallback = Callable[[float], None]


async def extract_slots(
    payload: SuggestionRequest,
    settings: Settings,
    timings: Optional[Dict[str, float]] = None,
    trace: Optional[Dict[str, Any]] = None,
    metrics_callback: Optional[LLMMetricsCallback] = None,
) -> Tuple[SlotResponse, str]:
    """
    Extract slots from a suggestion request using the configured LLM client.

    Returns:
        SlotResponse and source indicator (provided | cache | llm | heuristic)
    """
    if payload.force_slots:
        return payload.force_slots, "provided"

    llm_client = LLMClient(settings)
    start = time.perf_counter()

    loop = asyncio.get_running_loop()
    slots = await loop.run_in_executor(
        None, llm_client.extract_slots, payload.query, payload.language
    )

    duration_ms = round((time.perf_counter() - start) * 1000, 2)

    if timings is not None:
        timings["llm_ms"] = duration_ms

    if metrics_callback is not None:
        metrics_callback(duration_ms / 1000.0)

    slots_source = llm_client.last_source or "heuristic"

    if trace is not None:
        trace["llm"] = {
            "provider": settings.llm_provider,
            "model": getattr(settings, "llm_model", None),
            "temperature": getattr(settings, "llm_temperature", None),
            "duration_ms": duration_ms,
            "retries": getattr(settings, "llm_max_retries", 0),
            "source": slots_source,
        }

    return slots, slots_source


__all__ = ["extract_slots", "LLMMetricsCallback"]
