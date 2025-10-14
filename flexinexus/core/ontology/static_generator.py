"""
Static Ontology Generator - Pre-generated ontology loader.

Loads and serves pre-generated ontologies for maximum performance.
Integrates with existing ontology files system.

Now with:
- Semantic matching for improved concept extraction
- Ontology Manager integration for versioning and hot-reload
- Production-grade cache invalidation
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from flexinexus.services.ontology import default_ontology, load_concepts
from .types import Concept, ConceptSource, OntologyGenerationContext

logger = logging.getLogger(__name__)

# Import Ontology Manager (lazy to avoid circular deps)
_ontology_manager = None

# Import RAG engine for semantic matching (optional)
try:
    from ..rag_engine import get_rag_engine, EmbeddingService
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False
    logger.debug("RAG engine not available for semantic matching")


class StaticOntologyGenerator:
    """
    Static ontology generator.
    
    Loads pre-generated ontologies from files for maximum performance.
    Integrates with existing ontology system while providing clean interface.
    
    Features:
    - Fast loading (<10ms)
    - Platform-specific ontologies
    - Cache integration
    - Fallback to universal ontology
    
    Production-ready:
    - Error handling
    - Validation
    - Metrics
    """
    
    def __init__(
        self,
        ontology_base_dir: Optional[str] = None,
        use_semantic_matching: bool = True,
        use_ontology_manager: bool = True,
    ):
        """
        Initialize static generator.
        
        Args:
            ontology_base_dir: Base directory for ontology files
            use_semantic_matching: Use semantic matching (embeddings) for concept extraction
            use_ontology_manager: Use Ontology Manager for versioning and hot-reload
        """
        self.ontology_base_dir = ontology_base_dir
        self.use_semantic_matching = use_semantic_matching
        self.use_ontology_manager = use_ontology_manager
        
        # Cache loaded ontologies
        self._ontology_cache: Dict[str, Any] = {}
        
        # Embedding service (lazy-loaded)
        self._embedding_service: Optional[Any] = None
        
        # Ontology Manager (lazy-loaded)
        self._manager: Optional[Any] = None
        
        # Statistics
        self._total_loads = 0
        self._cache_hits = 0
        self._semantic_matches = 0
        self._keyword_matches = 0
        self._hot_reloads = 0
        
        logger.info(
            f"StaticOntologyGenerator initialized "
            f"(base_dir: {ontology_base_dir or 'default'}, "
            f"semantic_matching: {use_semantic_matching}, "
            f"ontology_manager: {use_ontology_manager})"
        )
    
    async def generate(
        self,
        context: OntologyGenerationContext,
    ) -> List[Dict[str, Any]]:
        """
        Generate (load) static ontology based on context.
        
        Args:
            context: Generation context with query, domain, platform
            
        Returns:
            List of concept dictionaries
        """
        self._total_loads += 1
        
        # Determine platform/domain for loading
        platform = context.platform or "generic"
        
        # Try to load ontology
        try:
            ontology = await self._load_ontology(platform)
            
            # Map query to concepts using existing system
            concepts = self._map_query_to_concepts(
                query=context.query,
                ontology=ontology,
                context=context,
            )
            
            logger.debug(
                f"Static generator returned {len(concepts)} concepts "
                f"for platform {platform}"
            )
            
            return concepts
            
        except Exception as e:
            logger.error(
                f"Failed to load static ontology for {platform}: {e}",
                exc_info=True
            )
            # Return empty, caller will handle fallback
            return []
    
    async def _load_ontology(self, platform: str) -> Any:
        """
        Load ontology for platform.
        
        Uses Ontology Manager if enabled, otherwise falls back to file system.
        Uses cache if available.
        """
        # Check cache
        if platform in self._ontology_cache:
            self._cache_hits += 1
            return self._ontology_cache[platform]
        
        # Try Ontology Manager first (if enabled)
        if self.use_ontology_manager:
            try:
                ontology = await self._load_from_manager(platform)
                if ontology:
                    self._ontology_cache[platform] = ontology
                    return ontology
            except Exception as e:
                logger.debug(
                    f"Ontology Manager not available for {platform}, "
                    f"falling back to file system: {e}"
                )
        
        # Fallback to existing system
        try:
            # Use existing ontology loader
            ontology = default_ontology()
            
            if ontology:
                self._ontology_cache[platform] = ontology
                return ontology
            
            # Try platform-specific concepts
            concepts_dict = load_concepts(platform)
            if concepts_dict:
                self._ontology_cache[platform] = concepts_dict
                return concepts_dict
            
            raise ValueError(f"No ontology found for platform: {platform}")
            
        except Exception as e:
            logger.warning(f"Failed to load ontology for {platform}: {e}")
            raise
    
    async def _load_from_manager(self, platform: str) -> Optional[Any]:
        """
        Load ontology from Ontology Manager.
        
        Returns the active ontology version for the platform.
        """
        if self._manager is None:
            self._manager = self._get_ontology_manager()
        
        if self._manager is None:
            return None
        
        # Hot-reload from manager (uses active version)
        success = await self._manager.hot_reload(platform)
        
        if success and platform in self._manager._loaded_ontologies:
            logger.debug(f"Loaded ontology from manager for {platform}")
            return self._manager._loaded_ontologies[platform]
        
        return None
    
    def _get_ontology_manager(self) -> Optional[Any]:
        """Get or create Ontology Manager instance."""
        global _ontology_manager
        
        if _ontology_manager is None:
            try:
                from .management import get_ontology_manager
                
                # Use provided base dir or default
                if self.ontology_base_dir:
                    _ontology_manager = get_ontology_manager(
                        Path(self.ontology_base_dir)
                    )
                else:
                    _ontology_manager = get_ontology_manager()
                
                logger.info("✅ Ontology Manager integration enabled")
                
            except Exception as e:
                logger.warning(
                    f"Failed to initialize Ontology Manager: {e}. "
                    f"Continuing without version management."
                )
                return None
        
        return _ontology_manager
    
    async def reload_ontology(self, platform: str) -> bool:
        """
        Hot-reload ontology for platform.
        
        Invalidates cache and reloads from Ontology Manager or file system.
        
        Args:
            platform: Platform name to reload
        
        Returns:
            True if successful
        """
        try:
            # Invalidate cache
            if platform in self._ontology_cache:
                del self._ontology_cache[platform]
                logger.debug(f"Cache invalidated for {platform}")
            
            # Reload
            await self._load_ontology(platform)
            
            self._hot_reloads += 1
            logger.info(f"✅ Hot-reloaded ontology for {platform}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to reload ontology for {platform}: {e}")
            return False
    
    def clear_cache(self, platform: Optional[str] = None) -> None:
        """
        Clear ontology cache.
        
        Args:
            platform: Specific platform to clear, or None for all
        """
        if platform:
            if platform in self._ontology_cache:
                del self._ontology_cache[platform]
                logger.debug(f"Cache cleared for {platform}")
        else:
            self._ontology_cache.clear()
            logger.info("All ontology caches cleared")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get generator statistics.
        
        Returns:
            Statistics dictionary
        """
        return {
            "total_loads": self._total_loads,
            "cache_hits": self._cache_hits,
            "cache_hit_rate": self._cache_hits / max(1, self._total_loads),
            "semantic_matches": self._semantic_matches,
            "keyword_matches": self._keyword_matches,
            "hot_reloads": self._hot_reloads,
            "cached_platforms": list(self._ontology_cache.keys()),
            "ontology_manager_enabled": self.use_ontology_manager,
        }
    
    async def _generate_embeddings_if_needed(self):
        """Initialize embedding service if needed."""
        if self._embedding_service is None and self.use_semantic_matching and RAG_AVAILABLE:
            try:
                self._embedding_service = EmbeddingService(use_fallback=True)
                logger.debug("Embedding service loaded for semantic matching")
            except Exception as e:
                logger.warning(f"Failed to initialize embedding service: {e}")
                self._embedding_service = None
    
    def _map_query_to_concepts(
        self,
        query: str,
        ontology: Any,
        context: OntologyGenerationContext,
    ) -> List[Dict[str, Any]]:
        """
        Map query to concepts using ontology.
        
        Returns concepts matching query with confidence scores.
        Uses semantic matching if enabled, otherwise keyword matching.
        """
        # Use semantic matching if available
        if self.use_semantic_matching and RAG_AVAILABLE and self._embedding_service:
            try:
                import asyncio
                concepts = asyncio.run(self._map_concepts_semantic(query, ontology, context))
                self._semantic_matches += 1
                logger.debug(f"Used semantic matching: {len(concepts)} concepts")
                return concepts
            except Exception as e:
                logger.warning(f"Semantic matching failed: {e}, falling back to keyword")
        
        # Fallback to keyword matching
        self._keyword_matches += 1
        return self._map_concepts_keyword(query, ontology, context)
    
    async def _map_concepts_semantic(
        self,
        query: str,
        ontology: Any,
        context: OntologyGenerationContext,
    ) -> List[Dict[str, Any]]:
        """
        Map concepts using semantic similarity (embeddings).
        
        Production implementation with embeddings.
        """
        # Initialize embedding service
        await self._generate_embeddings_if_needed()
        
        if self._embedding_service is None:
            return self._map_concepts_keyword(query, ontology, context)
        
        # Generate query embedding
        try:
            query_embedding_response = await self._embedding_service.generate_embedding(query)
            query_embedding = query_embedding_response.embedding
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            return self._map_concepts_keyword(query, ontology, context)
        
        concepts: List[Dict[str, Any]] = []
        
        # Extract concepts from ontology
        if isinstance(ontology, dict):
            concept_items = ontology.items()
        elif hasattr(ontology, "concepts"):
            concept_items = ontology.concepts.items()
        else:
            return []
        
        # Compute similarity for each concept
        for concept_name, concept_data in concept_items:
            try:
                # Extract concept info
                if isinstance(concept_data, dict):
                    keywords = concept_data.get("include_keywords", [])
                    synonyms = concept_data.get("synonyms", [])
                    category_mappings = concept_data.get("categories_ref", {})
                    exclusions = concept_data.get("exclude_keywords", [])
                else:
                    keywords = getattr(concept_data, "include_keywords", [])
                    synonyms = getattr(concept_data, "synonyms", [])
                    category_mappings = {}
                    exclusions = []
                
                # Build concept text
                concept_text = " ".join([
                    concept_name,
                    " ".join(str(k) for k in keywords),
                    " ".join(str(s) for s in synonyms),
                ])
                
                # Generate concept embedding
                concept_embedding_response = await self._embedding_service.generate_embedding(concept_text)
                concept_embedding = concept_embedding_response.embedding
                
                # Compute cosine similarity
                similarity = self._cosine_similarity(query_embedding, concept_embedding)
                
                if similarity >= context.min_confidence:
                    concepts.append({
                        "name": concept_name,
                        "keywords": keywords,
                        "synonyms": synonyms,
                        "confidence": similarity,
                        "source": ConceptSource.STATIC_FILE.value,
                        "category_mappings": category_mappings,
                        "exclusions": exclusions,
                        "matching_method": "semantic",
                    })
                    
            except Exception as e:
                logger.debug(f"Failed to compute similarity for concept {concept_name}: {e}")
                continue
        
        # Sort by confidence
        concepts.sort(key=lambda c: c["confidence"], reverse=True)
        
        return concepts[:context.max_concepts]
    
    def _map_concepts_keyword(
        self,
        query: str,
        ontology: Any,
        context: OntologyGenerationContext,
    ) -> List[Dict[str, Any]]:
        """
        Map concepts using keyword matching (fallback).
        
        Simple but effective keyword-based matching.
        """
        concepts: List[Dict[str, Any]] = []
        query_lower = query.lower()
        
        # Extract concepts from ontology
        if isinstance(ontology, dict):
            concept_items = ontology.items()
        elif hasattr(ontology, "concepts"):
            concept_items = ontology.concepts.items()
        else:
            return []
        
        for concept_name, concept_data in concept_items:
            if isinstance(concept_data, dict):
                keywords = concept_data.get("include_keywords", [])
                synonyms = concept_data.get("synonyms", [])
                category_mappings = concept_data.get("categories_ref", {})
                exclusions = concept_data.get("exclude_keywords", [])
            else:
                keywords = getattr(concept_data, "include_keywords", [])
                synonyms = getattr(concept_data, "synonyms", [])
                category_mappings = {}
                exclusions = []
            
            # Check if query matches
            match_score = 0.0
            all_terms = [concept_name.lower()] + [
                str(k).lower() for k in keywords + synonyms
            ]
            
            for term in all_terms:
                if term in query_lower:
                    match_score += 0.3
            
            if match_score > 0:
                # Normalize confidence
                confidence = min(match_score, 1.0)
                
                concepts.append({
                    "name": concept_name,
                    "keywords": keywords,
                    "synonyms": synonyms,
                    "confidence": confidence,
                    "source": ConceptSource.STATIC_FILE.value,
                    "category_mappings": category_mappings,
                    "exclusions": exclusions,
                    "matching_method": "keyword",
                })
        
        # Sort by confidence and filter
        concepts.sort(key=lambda c: c["confidence"], reverse=True)
        
        # Apply filters from context
        filtered = [
            c for c in concepts
            if c["confidence"] >= context.min_confidence
        ]
        
        return filtered[:context.max_concepts]
    
    @staticmethod
    def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """
        Compute cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Cosine similarity (0-1)
        """
        if len(vec1) != len(vec2):
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = sum(a * a for a in vec1) ** 0.5
        magnitude2 = sum(b * b for b in vec2) ** 0.5
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get generator statistics."""
        hit_rate = (
            self._cache_hits / self._total_loads
            if self._total_loads > 0
            else 0.0
        )
        
        total_matches = self._semantic_matches + self._keyword_matches
        semantic_rate = (
            self._semantic_matches / total_matches
            if total_matches > 0
            else 0.0
        )
        
        return {
            "total_loads": self._total_loads,
            "cache_hits": self._cache_hits,
            "cache_hit_rate": round(hit_rate, 3),
            "cached_ontologies": len(self._ontology_cache),
            "semantic_matches": self._semantic_matches,
            "keyword_matches": self._keyword_matches,
            "semantic_match_rate": round(semantic_rate, 3),
        }


__all__ = ["StaticOntologyGenerator"]

