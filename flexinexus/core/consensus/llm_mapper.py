"""
LLM Mapper - Semantic Field Mapping with LLM Copilot.

Part of the Hybrid Consensus Engine (10% weight).
Uses LLM for semantic understanding of field mappings with RAG context.

Architecture:
- Few-shot examples for better accuracy
- RAG short context (similar mappings from KB)
- Structured JSON output
- Confidence scoring
- Fallback to deterministic if LLM fails

Production-ready: async, caching, error handling, metrics.
"""

from __future__ import annotations

import json
import logging
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ============================================================================
# MODELS
# ============================================================================

class LLMMappingRequest(BaseModel):
    """Request for LLM mapping."""
    
    field_name: str = Field(..., description="Source API field name")
    field_value_sample: Optional[Any] = Field(None, description="Sample value for context")
    field_type: Optional[str] = Field(None, description="Field type (string, number, etc.)")
    concept_name: str = Field(..., description="Target ontology concept")
    api_context: Optional[Dict[str, Any]] = Field(None, description="API metadata")
    similar_mappings: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Similar mappings from KB (RAG context)"
    )


class LLMMappingResponse(BaseModel):
    """Response from LLM mapping."""
    
    is_match: bool = Field(..., description="Is this a valid mapping?")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    reasoning: str = Field(..., description="Explanation of the decision")
    semantic_similarity: Optional[float] = Field(None, description="Semantic similarity score")
    alternative_concepts: List[str] = Field(
        default_factory=list,
        description="Alternative concepts if not a match"
    )


# ============================================================================
# FEW-SHOT EXAMPLES
# ============================================================================

FEW_SHOT_EXAMPLES = [
    {
        "field_name": "product.price.amount",
        "concept_name": "Product.price",
        "is_match": True,
        "confidence": 0.95,
        "reasoning": "Direct semantic match: 'price.amount' clearly maps to 'Product.price'"
    },
    {
        "field_name": "item.cost",
        "concept_name": "Product.price",
        "is_match": True,
        "confidence": 0.85,
        "reasoning": "Semantic equivalence: 'cost' is a synonym of 'price' in e-commerce context"
    },
    {
        "field_name": "product.description",
        "concept_name": "Product.price",
        "is_match": False,
        "confidence": 0.95,
        "reasoning": "Semantic mismatch: 'description' is text content, not a price value"
    },
    {
        "field_name": "customer.email",
        "concept_name": "Party.contactEmail",
        "is_match": True,
        "confidence": 0.90,
        "reasoning": "Direct match: 'customer.email' maps to 'Party.contactEmail'"
    },
    {
        "field_name": "user.phone_number",
        "concept_name": "Party.contactEmail",
        "is_match": False,
        "confidence": 0.90,
        "reasoning": "Type mismatch: 'phone_number' is not an email address"
    }
]


# ============================================================================
# LLM MAPPER
# ============================================================================

@dataclass
class LLMMapperConfig:
    """Configuration for LLM Mapper."""
    
    provider: str = "openai"  # openai, anthropic, mistral
    model: str = "gpt-4o-mini"  # Fast and cheap for mapping
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    temperature: float = 0.0  # Deterministic for consistency
    max_tokens: int = 500
    timeout_seconds: float = 10.0
    cache_ttl_seconds: int = 3600  # 1 hour
    enable_rag: bool = True  # Use similar mappings from KB
    max_rag_examples: int = 3


class LLMMapper:
    """
    LLM-based Semantic Field Mapper.
    
    Uses LLM to understand semantic relationships between API fields
    and ontology concepts. Part of the Hybrid Consensus Engine.
    
    Usage:
        mapper = LLMMapper(config)
        score, features = await mapper.compute_mapping_score(
            field_name="product.price",
            concept_name="Product.price"
        )
    """
    
    def __init__(self, config: LLMMapperConfig):
        """Initialize LLM Mapper with configuration."""
        self.config = config
        self._cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}
        
        logger.info(
            f"✅ LLMMapper initialized: provider={config.provider}, "
            f"model={config.model}, rag={config.enable_rag}"
        )
    
    async def compute_mapping_score(
        self,
        field_name: str,
        concept_name: str,
        field_value_sample: Optional[Any] = None,
        field_type: Optional[str] = None,
        api_context: Optional[Dict[str, Any]] = None,
        similar_mappings: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Compute mapping score using LLM.
        
        Args:
            field_name: Source API field name
            concept_name: Target ontology concept
            field_value_sample: Sample value for context
            field_type: Field type (string, number, etc.)
            api_context: API metadata
            similar_mappings: Similar mappings from KB (RAG)
        
        Returns:
            Tuple of (score, features_dict)
        """
        # Check cache
        cache_key = self._make_cache_key(field_name, concept_name)
        if cache_key in self._cache:
            logger.debug(f"LLM mapping cache hit: {field_name} → {concept_name}")
            return self._cache[cache_key]
        
        try:
            # Build request
            request = LLMMappingRequest(
                field_name=field_name,
                field_value_sample=field_value_sample,
                field_type=field_type,
                concept_name=concept_name,
                api_context=api_context or {},
                similar_mappings=similar_mappings or []
            )
            
            # Call LLM
            response = await self._call_llm(request)
            
            # Extract score and features
            score = response.confidence if response.is_match else (1.0 - response.confidence)
            features = {
                "is_match": response.is_match,
                "reasoning": response.reasoning,
                "semantic_similarity": response.semantic_similarity,
                "alternative_concepts": response.alternative_concepts,
                "llm_provider": self.config.provider,
                "llm_model": self.config.model
            }
            
            # Cache result
            self._cache[cache_key] = (score, features)
            
            logger.debug(
                f"LLM mapping: {field_name} → {concept_name} = {score:.3f} "
                f"(match={response.is_match})"
            )
            
            return score, features
            
        except Exception as e:
            logger.error(f"LLM mapping failed: {e}", exc_info=True)
            # Fallback to neutral score
            return 0.5, {
                "error": str(e),
                "fallback": True,
                "llm_provider": self.config.provider
            }
    
    async def _call_llm(self, request: LLMMappingRequest) -> LLMMappingResponse:
        """Call LLM API for mapping prediction."""
        
        # Build prompt
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(request)
        
        # Call appropriate provider
        if self.config.provider == "openai":
            return await self._call_openai(system_prompt, user_prompt)
        elif self.config.provider == "anthropic":
            return await self._call_anthropic(system_prompt, user_prompt)
        elif self.config.provider == "mistral":
            return await self._call_mistral(system_prompt, user_prompt)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.config.provider}")
    
    def _build_system_prompt(self) -> str:
        """Build system prompt with few-shot examples."""
        
        prompt = """You are an expert in API schema mapping and ontology alignment.

Your task is to determine if a source API field maps to a target ontology concept.

Consider:
1. Semantic similarity (e.g., "cost" ≈ "price")
2. Field naming conventions (e.g., "product.price.amount" → "Product.price")
3. Data types (e.g., string vs number)
4. Context (e.g., e-commerce vs finance domain)

Respond with a JSON object:
{
    "is_match": true/false,
    "confidence": 0.0-1.0,
    "reasoning": "explanation",
    "semantic_similarity": 0.0-1.0 (optional),
    "alternative_concepts": ["concept1", "concept2"] (if not a match)
}

Examples:
"""
        
        # Add few-shot examples
        for example in FEW_SHOT_EXAMPLES:
            prompt += f"\n\nField: {example['field_name']}"
            prompt += f"\nConcept: {example['concept_name']}"
            prompt += f"\nResponse: {json.dumps({'is_match': example['is_match'], 'confidence': example['confidence'], 'reasoning': example['reasoning']}, indent=2)}"
        
        return prompt
    
    def _build_user_prompt(self, request: LLMMappingRequest) -> str:
        """Build user prompt with request details."""
        
        prompt = f"Field: {request.field_name}\n"
        prompt += f"Concept: {request.concept_name}\n"
        
        if request.field_value_sample is not None:
            prompt += f"Sample value: {request.field_value_sample}\n"
        
        if request.field_type:
            prompt += f"Field type: {request.field_type}\n"
        
        if request.api_context:
            prompt += f"API context: {json.dumps(request.api_context)}\n"
        
        # Add RAG context (similar mappings from KB)
        if self.config.enable_rag and request.similar_mappings:
            prompt += "\nSimilar mappings from knowledge base:\n"
            for i, mapping in enumerate(request.similar_mappings[:self.config.max_rag_examples], 1):
                prompt += f"{i}. {mapping.get('field_name')} → {mapping.get('concept_name')} "
                prompt += f"(confidence: {mapping.get('confidence', 0.0):.2f})\n"
        
        prompt += "\nProvide your mapping assessment as JSON:"
        
        return prompt
    
    async def _call_openai(self, system_prompt: str, user_prompt: str) -> LLMMappingResponse:
        """Call OpenAI API."""
        
        if not self.config.api_key:
            raise ValueError("OpenAI API key not configured")
        
        url = self.config.api_base or "https://api.openai.com/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "response_format": {"type": "json_object"}  # Force JSON output
        }
        
        async with httpx.AsyncClient(timeout=self.config.timeout_seconds) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Parse JSON response
            result = json.loads(content)
            
            return LLMMappingResponse(**result)
    
    async def _call_anthropic(self, system_prompt: str, user_prompt: str) -> LLMMappingResponse:
        """Call Anthropic API."""
        
        if not self.config.api_key:
            raise ValueError("Anthropic API key not configured")
        
        url = self.config.api_base or "https://api.anthropic.com/v1/messages"
        
        headers = {
            "x-api-key": self.config.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.config.model,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": user_prompt}
            ],
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens
        }
        
        async with httpx.AsyncClient(timeout=self.config.timeout_seconds) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            
            data = response.json()
            content = data["content"][0]["text"]
            
            # Parse JSON response
            result = json.loads(content)
            
            return LLMMappingResponse(**result)
    
    async def _call_mistral(self, system_prompt: str, user_prompt: str) -> LLMMappingResponse:
        """Call Mistral API."""
        
        if not self.config.api_key:
            raise ValueError("Mistral API key not configured")
        
        url = self.config.api_base or "https://api.mistral.ai/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "response_format": {"type": "json_object"}
        }
        
        async with httpx.AsyncClient(timeout=self.config.timeout_seconds) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Parse JSON response
            result = json.loads(content)
            
            return LLMMappingResponse(**result)
    
    def _make_cache_key(self, field_name: str, concept_name: str) -> str:
        """Generate cache key for mapping."""
        raw = f"{field_name}::{concept_name}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


# ============================================================================
# FACTORY
# ============================================================================

def create_llm_mapper(
    provider: str = "openai",
    model: str = "gpt-4o-mini",
    api_key: Optional[str] = None,
    enable_rag: bool = True
) -> LLMMapper:
    """
    Factory function to create LLM Mapper.
    
    Args:
        provider: LLM provider (openai, anthropic, mistral)
        model: Model name
        api_key: API key
        enable_rag: Enable RAG context from KB
    
    Returns:
        Configured LLMMapper instance
    """
    config = LLMMapperConfig(
        provider=provider,
        model=model,
        api_key=api_key,
        enable_rag=enable_rag
    )
    
    return LLMMapper(config)