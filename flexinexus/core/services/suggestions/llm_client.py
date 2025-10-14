"""
LLM Client for V2 suggestions (Standalone).

Features:
- Slot extraction (relation, age, interests, occasion, budget)
- OpenAI and Anthropic support
- Heuristic fallback if LLM unavailable
- Caching via parent service cache

Zero dependencies on app.services, app.config.
"""

from __future__ import annotations

import json
import logging
from typing import Dict, List, Optional, Any
import httpx

from .models import SlotResponse

logger = logging.getLogger("app.routers_v2.suggestions.llm_client")

# ============================================================================
# LLM Prompts & Schema
# ============================================================================

SYSTEM_PROMPT = (
    "EXTRACTION UNIQUEMENT. Retourne un JSON strict selon le schema donné. "
    "Aucune proposition de produit."
)

SLOT_SCHEMA = {
    "type": "object",
    "required": ["relation", "age", "interests", "occasion", "budget_eur", "mode", "constraints"],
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


# ============================================================================
# Heuristic Fallback
# ============================================================================

def extract_slots_heuristic(text: str) -> SlotResponse:
    """
    Heuristic slot extraction (fallback when LLM unavailable).

    Simple pattern matching for common French patterns.
    """
    text_lower = text.lower()

    # Detect relation
    relation = "autre"
    if any(word in text_lower for word in ["papa", "père", "père", "dad", "father"]):
        relation = "pere"
    elif any(word in text_lower for word in ["maman", "mère", "mère", "mom", "mother"]):
        relation = "mere"
    elif any(word in text_lower for word in ["ami", "amie", "friend", "copain"]):
        relation = "ami"
    elif any(word in text_lower for word in ["moi", "me", "myself", "pour moi"]):
        relation = "soi"

    # Detect occasion
    occasion = "none"
    if any(word in text_lower for word in ["noel", "noël", "christmas", "xmas"]):
        occasion = "noel"
    elif any(word in text_lower for word in ["anniversaire", "birthday", "bday"]):
        occasion = "anniversaire"
    elif any(word in text_lower for word in ["fête", "fete", "celebration"]):
        occasion = "fetes"

    # Detect mode
    mode = "gift" if any(word in text_lower for word in ["cadeau", "gift", "offrir"]) else "personal"

    # Extract interests (simple keyword matching)
    interests = []
    interest_keywords = {
        "vin": ["vin", "wine"],
        "tech": ["tech", "gadget", "électronique"],
        "sport": ["sport", "fitness", "gym"],
        "cuisine": ["cuisine", "cooking", "chef"],
        "lecture": ["livre", "lecture", "book", "reading"],
        "musique": ["musique", "music", "instrument"],
        "voyage": ["voyage", "travel", "trip"],
        "jardinage": ["jardin", "garden", "plante"],
    }

    for interest, keywords in interest_keywords.items():
        if any(kw in text_lower for kw in keywords):
            interests.append(interest)

    # Detect constraints
    constraints = []
    if any(word in text_lower for word in ["senior", "âgé", "personneâgée"]):
        constraints.append("senior")
    if any(word in text_lower for word in ["eco", "écologique", "durable", "sustainable"]):
        constraints.append("eco-friendly")

    return SlotResponse(
        relation=relation,
        age=None,
        interests=interests,
        occasion=occasion,
        budget_eur=None,
        mode=mode,
        constraints=constraints,
    )


# ============================================================================
# LLM Client
# ============================================================================

class LLMClient:
    """
    LLM client for slot extraction.

    Supports:
    - OpenAI (GPT-4, GPT-3.5)
    - Anthropic (Claude)
    - Heuristic fallback
    """

    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.1,
        max_retries: int = 1,
    ):
        """
        Initialize LLM client.

        Args:
            provider: "openai" or "anthropic" (None = heuristic only)
            api_key: API key for the provider
            model: Model name (e.g., "gpt-4o-mini", "claude-3-haiku")
            temperature: Sampling temperature (0.0-1.0)
            max_retries: Max retry attempts
        """
        self.provider = provider
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries
        self.enabled = bool(provider and api_key)

        if self.enabled:
            logger.info(f"LLM client initialized: provider={provider}, model={model}")
        else:
            logger.info("LLM client disabled, using heuristic extraction only")

    async def extract_slots(
        self,
        text: str,
        language: str = "fr",
    ) -> SlotResponse:
        """
        Extract slots from user query.

        Args:
            text: User query text
            language: Query language ("fr", "en")

        Returns:
            SlotResponse with extracted information
        """
        if not text:
            return SlotResponse()

        # Try LLM if enabled
        if self.enabled:
            try:
                return await self._extract_with_llm(text, language)
            except Exception as exc:
                logger.warning(f"LLM extraction failed: {exc}, falling back to heuristic")

        # Fallback to heuristic
        return extract_slots_heuristic(text)

    async def _extract_with_llm(
        self,
        text: str,
        language: str,
    ) -> SlotResponse:
        """
        Extract slots using LLM API.

        Args:
            text: User query text
            language: Query language

        Returns:
            SlotResponse with extracted information

        Raises:
            Exception: If LLM call fails after retries
        """
        # Build messages
        user_prompt = (
            f"Texte utilisateur: {text.strip()}\n"
            f"Langue: {language}\n"
            f"Réponds uniquement avec du JSON valide."
        )

        attempts = 1 + self.max_retries
        last_error = None

        for attempt in range(attempts):
            try:
                if self.provider == "openai":
                    result = await self._call_openai(user_prompt)
                elif self.provider == "anthropic":
                    result = await self._call_anthropic(user_prompt)
                else:
                    raise ValueError(f"Unsupported provider: {self.provider}")

                # Parse and validate
                return SlotResponse(**result)

            except Exception as exc:
                last_error = exc
                logger.debug(f"LLM attempt {attempt + 1} failed: {exc}")

        # All attempts failed
        raise Exception(f"LLM extraction failed after {attempts} attempts: {last_error}")

    async def _call_openai(self, user_prompt: str) -> Dict[str, Any]:
        """
        Call OpenAI API.

        Args:
            user_prompt: User prompt text

        Returns:
            Parsed JSON response

        Raises:
            Exception: If API call fails
        """
        model = self.model or "gpt-4o-mini"
        url = "https://api.openai.com/v1/chat/completions"

        system_content = SYSTEM_PROMPT + " Schema:" + json.dumps(SLOT_SCHEMA, ensure_ascii=False)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": 500,
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()

            data = response.json()
            content = data["choices"][0]["message"]["content"]

            # Parse JSON from content
            return json.loads(content)

    async def _call_anthropic(self, user_prompt: str) -> Dict[str, Any]:
        """
        Call Anthropic API.

        Args:
            user_prompt: User prompt text

        Returns:
            Parsed JSON response

        Raises:
            Exception: If API call fails
        """
        model = self.model or "claude-3-haiku-20240307"
        url = "https://api.anthropic.com/v1/messages"

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

        payload = {
            "model": model,
            "max_tokens": 500,
            "temperature": self.temperature,
            "system": SYSTEM_PROMPT,
            "messages": [
                {"role": "user", "content": user_prompt},
            ],
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()

            data = response.json()
            content = data["content"][0]["text"]

            # Parse JSON from content
            return json.loads(content)


__all__ = [
    "LLMClient",
    "extract_slots_heuristic",
]
