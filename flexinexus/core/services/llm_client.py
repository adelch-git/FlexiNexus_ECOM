from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import httpx
from pydantic import ValidationError

from ..config import Settings, get_settings
from ..models.slots import SlotResponse
from ..utils.normalizer import normalize_text, parse_budget
from ..utils.redis_cache import cache_get, cache_set, RedisCache
import hashlib
from .ontology import default_ontology, detect_interests, detect_occasion, detect_recipient
from ..observability.tracing import create_span

logger = logging.getLogger("app.llm")

SYSTEM_PROMPT = (
    "EXTRACTION UNIQUEMENT. Retourne un JSON strict selon le schema donne. "
    "Aucune proposition de produit."
)
SCHEMA_DESCRIPTION = {
    "type": "object",
    "required": [
        "relation",
        "age",
        "interests",
        "occasion",
        "budget_eur",
        "mode",
        "constraints",
    ],
    "properties": {
        "relation": {"enum": ["pere", "mere", "ami", "soi", "autre"]},
        "age": {"type": ["integer", "null"], "minimum": 0, "maximum": 120},
        "interests": {"type": "array", "items": {"type": "string"}},
        "occasion": {"enum": ["noel", "anniversaire", "fetes", "none"]},
        "budget_eur": {"type": ["number", "null"], "minimum": 0},
        "mode": {"enum": ["gift", "personal"]},
        "constraints": {"type": "array", "items": {"type": "string"}},
    },
}


@dataclass
class LLMClient:
    settings: Settings
    last_source: str = field(init=False, default="fallback")

    def extract_slots(self, text: str, language: str = "fr") -> SlotResponse:
        self.last_source = "fallback"
        if not text:
            return self._fallback_slots("")

        if not self.settings.llm_enabled:
            self.last_source = "heuristic"
            return self._fallback_slots(text)

        error_message: Optional[str] = None
        attempts = 1 + max(0, self.settings.llm_max_retries)

        # Try Redis-backed prompt cache (if configured)
        try:
            key_raw = f"slots:{language}:{normalize_text(text)}"
            ver = getattr(self.settings, 'ontology_version', 'v0')
            default_plat = getattr(self.settings, 'default_platform', 'ebay')
            token = "0"
            try:
                if self.settings.redis_enabled:
                    rc = RedisCache(self.settings.redis_url or "", ssl=self.settings.redis_ssl)
                    token = str(rc.get_int(f"llm:ver_token:{default_plat}"))
            except Exception:
                token = "0"
            salted = f"v:{ver}|p:{default_plat}|t:{token}|{key_raw}"
            key = "llm:" + hashlib.sha1(salted.encode("utf-8")).hexdigest()
            cached = cache_get(key)
            if isinstance(cached, dict):
                try:
                    self.last_source = "cache"
                    return SlotResponse(**cached)
                except Exception:
                    pass
        except Exception:
            pass

        for attempt in range(attempts):
            try:
                messages = self._build_messages(text, language, error_message)
                raw = self._dispatch(messages)
                parsed = self._parse_json(raw)
                self.last_source = "llm"
                # store in cache
                try:
                    ttl = get_settings().llm_cache_ttl_seconds
                    cache_set(key, parsed, ttl)
                except Exception:
                    pass
                return SlotResponse(**parsed)
            except ValidationError as exc:
                logger.warning("llm.validation_error %s", exc)
                error_message = f"Validation error: {exc}"[:500]
            except Exception as exc:  # pragma: no cover - network failure
                logger.warning("llm.request_failed %s", exc)
                break

        self.last_source = "heuristic"
        return self._fallback_slots(text)

    def _build_messages(
        self, text: str, language: str, error_message: Optional[str]
    ) -> Dict[str, object]:
        system = SYSTEM_PROMPT + " Schema:" + json.dumps(SCHEMA_DESCRIPTION, ensure_ascii=False)
        user = (
            "Texte utilisateur: "
            + text.strip()
            + "\nLangue: "
            + language
            + "\nReponds uniquement avec du JSON valide."
        )
        if error_message:
            user += "\nDerniere erreur: " + error_message

        provider = self.settings.llm_provider or "openai"
        if provider == "anthropic":
            return {
                "provider": "anthropic",
                "system": SYSTEM_PROMPT,
                "messages": [{"role": "user", "content": user}],
            }
        return {
            "provider": "openai",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }

    def _dispatch(self, payload: Dict[str, object]) -> str:
        provider = payload.get("provider")
        if provider == "anthropic":
            return self._call_anthropic(payload)
        return self._call_openai(payload)

    def _call_openai(self, payload: Dict[str, object]) -> str:
        messages: List[Dict[str, str]] = payload["messages"]  # type: ignore[assignment]
        model = self.settings.llm_model or "gpt-4o-mini"
        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key}",
        }
        body = {
            "model": model,
            "messages": messages,
            "temperature": self.settings.llm_temperature,
            "response_format": {"type": "json_object"},
        }
        timeout = self.settings.paapi_timeout_seconds
        with create_span(
            "llm.openai.chat.completions",
            {
                "llm.provider": "openai",
                "llm.model": model,
                "llm.temperature": float(self.settings.llm_temperature),
            },
        ):
            with httpx.Client(timeout=timeout) as client:
                response = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
                response.raise_for_status()
                data = response.json()
        # Record tokens if available
        try:
            usage = data.get("usage") or {}
            prompt_toks = int(usage.get("prompt_tokens") or 0)
            comp_toks = int(usage.get("completion_tokens") or 0)
            from ..metrics.prometheus import get_metrics_registry
            reg = get_metrics_registry()
            reg.record_llm_tokens("openai", model, "prompt", prompt_toks)
            reg.record_llm_tokens("openai", model, "completion", comp_toks)
        except Exception:
            pass
        return data["choices"][0]["message"]["content"]

    def _call_anthropic(self, payload: Dict[str, object]) -> str:
        model = self.settings.llm_model or "claude-3-haiku-20240307"
        headers = {
            "x-api-key": self.settings.llm_api_key or "",
            "anthropic-version": "2023-06-01",
        }
        body = {
            "model": model,
            "max_output_tokens": 512,
            "temperature": self.settings.llm_temperature,
            "system": payload.get("system"),
            "messages": payload.get("messages"),
        }
        timeout = self.settings.paapi_timeout_seconds
        with create_span(
            "llm.anthropic.messages",
            {
                "llm.provider": "anthropic",
                "llm.model": model,
                "llm.temperature": float(self.settings.llm_temperature),
            },
        ):
            with httpx.Client(timeout=timeout) as client:
                response = client.post("https://api.anthropic.com/v1/messages", headers=headers, json=body)
                response.raise_for_status()
                data = response.json()
        content = "".join(part.get("text", "") for part in data.get("content", []))
        return content

    def _parse_json(self, raw: str) -> Dict[str, object]:
        return json.loads(raw)

    def _fallback_slots(self, text: str) -> SlotResponse:
        ont = default_ontology()
        relation_raw = detect_recipient(text, ont)
        relation_norm = normalize_text(relation_raw) if relation_raw else None
        relation_map = {
            "pere": "pere",
            "mere": "mere",
            "maman": "mere",
            "papa": "pere",
            "father": "pere",
            "mother": "mere",
            "ami": "ami",
            "amie": "ami",
            "friend": "ami",
            "soi": "soi",
        }
        relation = relation_map.get(relation_norm or "", "autre")

        interests = detect_interests(text, ont)
        occasion_raw = detect_occasion(text, ont)
        occasion = "none"
        if occasion_raw:
            occ_norm = normalize_text(occasion_raw)
            if "noel" in occ_norm:
                occasion = "noel"
            elif "ann" in occ_norm:
                occasion = "anniversaire"
            else:
                occasion = "fetes"

        budget_min, budget_max, _currency = parse_budget(text)
        budget = budget_max or budget_min

        constraints: List[str] = []
        lowered = normalize_text(text)
        if any(word in lowered for word in ["senior", "age", "agee", "aged", "75", "80"]):
            constraints.append("senior")
        if "eco" in lowered or "durable" in lowered:
            constraints.append("eco")

        return SlotResponse(
            relation=relation,
            age=None,
            interests=interests,
            occasion=occasion,
            budget_eur=budget,
            mode="gift",
            constraints=constraints,
        )


async def get_mapping_confidence(
    field_name: str,
    concept_name: str,
    sample_values: Optional[List[Any]] = None,
) -> float:
    """
    Uses an LLM to get a confidence score for a given field-to-concept mapping.

    Args:
        field_name: The name of the field from the source API.
        concept_name: The canonical concept name from the ontology.
        sample_values: A list of sample values for the field.

    Returns:
        A confidence score between 0.0 and 1.0.
    """
    settings = get_settings()
    if not settings.llm_enabled:
        return 0.0

    # Prepare the prompt
    prompt = (
        f"You are an API integration expert. Evaluate the mapping of an API field to a canonical concept. "
        f"Provide a confidence score as a float between 0.0 and 1.0. "
        f"Respond ONLY with a JSON object like this: {{'confidence_score': 0.85, 'reasoning': '...'}}.\n\n"
        f"Field Name: '{field_name}'\n"
        f"Canonical Concept: '{concept_name}'\n"
    )
    if sample_values:
        prompt += f"Sample Values: {json.dumps(sample_values[:5])}\n"

    # Caching
    cache_key = f"llm_confidence:{hashlib.sha1(prompt.encode('utf-8')).hexdigest()}"
    cached = cache_get(cache_key)
    if isinstance(cached, dict) and 'confidence_score' in cached:
        return float(cached['confidence_score'])

    # Call LLM
    try:
        client = LLMClient(settings)
        messages = {
            "provider": "openai",
            "messages": [
                {"role": "system", "content": prompt},
            ],
        }
        raw_response = client._dispatch(messages)
        parsed_json = json.loads(raw_response)
        score = float(parsed_json.get('confidence_score', 0.0))

        # Cache the result
        cache_set(cache_key, parsed_json, ttl=settings.llm_cache_ttl_seconds)

        return score
    except Exception as e:
        logger.warning(f"LLM confidence scoring failed for '{field_name}': {e}")
        return 0.0


__all__ = ["LLMClient", "get_mapping_confidence"]
