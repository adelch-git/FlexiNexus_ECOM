"""
Dynamic Ontology Generator - On-the-fly LLM-based generation.

Generates ontology concepts on-the-fly using LLM for maximum adaptability.
Target: <200ms generation time.

Production implementation using Enhanced LLM Service.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

from flexinexus.services.llm_enhanced import (
    get_enhanced_llm_service,
    ConceptExtractionRequest,
    EnhancedLLMService,
)
from .types import ConceptSource, OntologyGenerationContext

logger = logging.getLogger(__name__)


class DynamicOntologyGenerator:
    """
    Dynamic ontology generator - Revolutionary on-the-fly generation.
    
    Generates concepts in real-time using:
    - LLM (GPT-4, Claude) for concept extraction
    - Semantic embeddings for similarity
    - Domain-specific prompts
    
    Features:
    - Fast generation (<200ms target)
    - Domain-aware prompts
    - Confidence scoring
    - Caching of results
    
    Production-ready:
    - Async LLM calls
    - Timeout handling
    - Fallback strategies
    - Performance monitoring
    """
    
    def __init__(
        self,
        llm_service: Optional[EnhancedLLMService] = None,
        max_generation_time_ms: float = 20000.0,  # 20s for real API calls (was 200ms)
        use_embeddings: bool = False,
    ):
        """
        Initialize dynamic generator.
        
        Args:
            llm_service: Enhanced LLM service for concept generation (production-ready)
            max_generation_time_ms: Maximum generation time
            use_embeddings: Whether to use embeddings for similarity
        """
        self.llm_service = llm_service or get_enhanced_llm_service()
        self.max_generation_time_ms = max_generation_time_ms
        self.use_embeddings = use_embeddings
        
        # Statistics
        self._total_generations = 0
        self._successful_generations = 0
        self._timeout_count = 0
        self._avg_generation_time_ms = 0.0
        
        logger.info(
            f"DynamicOntologyGenerator initialized "
            f"(max_time: {max_generation_time_ms}ms, "
            f"embeddings: {use_embeddings}, "
            f"llm: {self.llm_service.settings.llm_provider})"
        )
    
    async def generate(
        self,
        context: OntologyGenerationContext,
    ) -> List[Dict[str, Any]]:
        """
        Generate concepts dynamically from query.
        
        Uses LLM to extract semantic concepts and keywords.
        
        Args:
            context: Generation context with query and domain
            
        Returns:
            List of dynamically generated concepts
        """
        start_time = time.perf_counter()
        self._total_generations += 1
        
        try:
            # Generate with timeout
            concepts = await asyncio.wait_for(
                self._generate_with_llm(context),
                timeout=self.max_generation_time_ms / 1000.0
            )
            
            generation_time_ms = (time.perf_counter() - start_time) * 1000
            self._avg_generation_time_ms = (
                (self._avg_generation_time_ms * (self._total_generations - 1) +
                 generation_time_ms) / self._total_generations
            )
            
            self._successful_generations += 1
            
            logger.info(
                f"Dynamic generation completed: {len(concepts)} concepts "
                f"in {generation_time_ms:.2f}ms"
            )
            
            return concepts
            
        except asyncio.TimeoutError:
            self._timeout_count += 1
            logger.warning(
                f"Dynamic generation timeout after "
                f"{self.max_generation_time_ms}ms"
            )
            # Return empty, hybrid mode will handle fallback
            return []
        
        except Exception as e:
            logger.error(
                f"Dynamic generation failed: {e}",
                exc_info=True
            )
            return []
    
    async def _generate_with_llm(
        self,
        context: OntologyGenerationContext,
    ) -> List[Dict[str, Any]]:
        """
        Generate concepts using LLM (PRODUCTION IMPLEMENTATION).
        
        Uses Enhanced LLM Service with Claude or GPT-4.
        """
        if not self.llm_service.settings.llm_enabled:
            logger.debug("LLM not enabled, using rule-based fallback")
            return self._generate_rule_based(context)
        
        try:
            # Build request
            request = ConceptExtractionRequest(
                query=context.query,
                domain=context.domain,
                max_concepts=context.max_concepts,
                # Future enhancement: Extract language from context
                language="fr"  # Default to French for now
            )
            
            # Call LLM service
            response = await self.llm_service.extract_concepts(request)
            
            # Convert to ontology format
            concepts = []
            for concept in response.concepts:
                concepts.append({
                    "name": concept.name,
                    "keywords": concept.keywords,
                    "synonyms": concept.synonyms,
                    "confidence": concept.confidence,
                    "source": ConceptSource.DYNAMIC_LLM.value,
                    "category_mappings": {context.platform: [concept.category]} if concept.category and context.platform else {},
                    "exclusions": [],
                })
            
            logger.info(
                f"LLM generated {len(concepts)} concepts "
                f"(confidence: {response.confidence:.2f}, "
                f"time: {response.processing_time_ms:.2f}ms)"
            )
            
            return concepts
            
        except Exception as e:
            logger.error(f"LLM generation failed: {e}", exc_info=True)
            # Fallback to rule-based
            logger.info("Falling back to rule-based generation")
            return self._generate_rule_based(context)
    
    def _generate_rule_based(
        self,
        context: OntologyGenerationContext,
    ) -> List[Dict[str, Any]]:
        """
        Rule-based fallback for dynamic generation.
        
        Extracts concepts from query using simple NLP.
        """
        query = context.query.lower()
        
        # Simple concept extraction
        # In production, use spaCy or similar for NER
        
        concepts: List[Dict[str, Any]] = []
        
        # Extract main keywords (simple tokenization)
        words = [
            w.strip() for w in query.split()
            if len(w.strip()) > 3
        ]
        
        # Create concepts from important words
        for word in words[:context.max_concepts]:
            concepts.append({
                "name": word,
                "keywords": [word],
                "confidence": 0.6,  # Medium confidence for rule-based
                "synonyms": [],
                "source": ConceptSource.DYNAMIC_ML.value,
                "category_mappings": {},
                "exclusions": [],
            })
        
        # If no concepts, create generic one
        if not concepts:
            concepts.append({
                "name": "general",
                "keywords": [query],
                "confidence": 0.5,
                "synonyms": [],
                "source": ConceptSource.DYNAMIC_ML.value,
                "category_mappings": {},
                "exclusions": [],
            })
        
        return concepts
    
    def get_stats(self) -> Dict[str, Any]:
        """Get generator statistics."""
        success_rate = (
            self._successful_generations / self._total_generations
            if self._total_generations > 0
            else 0.0
        )
        
        timeout_rate = (
            self._timeout_count / self._total_generations
            if self._total_generations > 0
            else 0.0
        )
        
        return {
            "total_generations": self._total_generations,
            "successful_generations": self._successful_generations,
            "timeout_count": self._timeout_count,
            "success_rate": round(success_rate, 3),
            "timeout_rate": round(timeout_rate, 3),
            "avg_generation_time_ms": round(self._avg_generation_time_ms, 2),
        }


__all__ = ["DynamicOntologyGenerator"]

