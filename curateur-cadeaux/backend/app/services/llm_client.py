from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import httpx
from pydantic import ValidationError

from ..config import Settings
from ..models.slots import SlotResponse
from ..utils.normalizer import normalize_text, parse_budget
from .ontology import default_ontology, detect_interests, detect_occasion, detect_recipient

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
            self.last_source = "heuristic"
        return self._fallback_slots(text)

        error_message: Optional[str] = None
        attempts = 1 + max(0, self.settings.llm_max_retries)

        for attempt in range(attempts):
            try:
                messages = self._build_messages(text, language, error_message)
                raw = self._dispatch(messages)
                parsed = self._parse_json(raw)
                self.last_source = "llm"
                return SlotResponse(**parsed)
            except ValidationError as exc:
                logger.warning("llm.validation_error %s", exc)
                error_message = f"Validation error: {exc}"[:500]
            except Exception as exc:  # pragma: no cover - network failure
                logger.warning("llm.request_failed %s", exc)
                break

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
        with httpx.Client(timeout=timeout) as client:
            response = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
            response.raise_for_status()
            data = response.json()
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


__all__ = ["LLMClient"]
