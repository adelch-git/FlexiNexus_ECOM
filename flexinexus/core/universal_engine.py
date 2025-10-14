"""
Universal Decision Engine - Core Implementation.

Production-ready universal engine that works across all domains.
State-of-the-art design following clean architecture principles.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any, Dict, List, Optional

# Setup logger first
logger = logging.getLogger(__name__)

# Import LLM service
try:
    from flexinexus.services.llm import EnhancedLLMService, get_enhanced_llm_service
    LLM_SERVICE_AVAILABLE = True
    logger.info("✅ LLM service loaded successfully")
except ImportError as e:
    LLM_SERVICE_AVAILABLE = False
    get_enhanced_llm_service = None  # type: ignore
    EnhancedLLMService = None  # type: ignore
    logger.warning(f"⚠️ LLM service not available: {e}")

from .types import (
    ConfidenceLevel,
    DataSourceAdapter,
    DomainContext,
    DomainType,
    ExplanationNode,
    RankedResult,
    UniversalQuery,
    UniversalResponse,
)

# Import L2R model
try:
    from flexinexus.core.ml.learning_to_rank import LearningToRankModel
    L2R_AVAILABLE = True
    logger.info("✅ Learning-to-Rank model loaded successfully")
except ImportError as e:
    L2R_AVAILABLE = False
    LearningToRankModel = None
    logger.warning(f"⚠️ Learning-to-Rank model not available: {e}")

# Import RAG engine (optional)
try:
    from .rag_engine import get_rag_engine, RAGEngine
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False
    logger.debug("RAG engine not available (optional)")
    RAGEngine = None

# Import Neural Ontology Network (revolutionary AI)
try:
    from flexinexus.core.ml.neural_ontology import NeuralOntologyNetwork
    from flexinexus.core.ml.embedding_engine import EmbeddingEngine
    NEURAL_ONTOLOGY_AVAILABLE = True
    logger.info("✅ Neural Ontology Network loaded successfully")
except ImportError as e:
    NEURAL_ONTOLOGY_AVAILABLE = False
    NeuralOntologyNetwork = None
    EmbeddingEngine = None
    logger.warning(f"⚠️ Neural Ontology Network not available: {e}")


class UniversalDecisionEngine:
    """
    Universal Decision Engine - Revolutionary core.
    
    This engine can work with ANY domain and ANY data source.
    It automatically detects domain, infers schema, generates ontology,
    and produces high-quality ranked results with explainability.
    
    State-of-the-art features:
    - Domain detection (ML-based)
    - Schema inference (automatic)
    - Hybrid ontology (static + dynamic)
    - Multi-modal understanding
    - Learning-to-rank
    - Explainability-first
    
    Production-ready:
    - Async-first design
    - Comprehensive error handling
    - Performance monitoring
    - Type-safe interfaces
    """
    
    def __init__(
        self,
        domain_detector: Optional[Any] = None,
        schema_inferer: Optional[Any] = None,
        ontology_engine: Optional[Any] = None,
        ranker: Optional[Any] = None,
        llm_service: Optional[EnhancedLLMService] = None,
        neural_ontology: Optional[NeuralOntologyNetwork] = None,
        embedding_engine: Optional[EmbeddingEngine] = None,
    ):
        """
        Initialize Universal Decision Engine with Revolutionary AI.

        Args:
            domain_detector: Domain detection component
            schema_inferer: Schema inference component
            ontology_engine: Hybrid ontology engine
            ranker: Universal ranking component
            llm_service: Enhanced LLM service for NLP tasks (production-ready)
            neural_ontology: Neural Ontology Network for AI-powered ontology generation
            embedding_engine: Semantic embedding engine for similarity and search
        """
        # Components (lazy-loaded if not provided)
        self._domain_detector = domain_detector
        self._schema_inferer = schema_inferer
        self._ontology_engine = ontology_engine
        self._ranker = ranker  # L2R model (lazy-loaded if None)
        
        # LLM service (optional - graceful fallback if not available)
        if llm_service is not None:
            self._llm_service = llm_service
        elif LLM_SERVICE_AVAILABLE and get_enhanced_llm_service is not None:
            self._llm_service = get_enhanced_llm_service()
        else:
            self._llm_service = None
        
        self._rag_engine = None  # RAG engine (lazy-loaded)

        # Revolutionary AI Components
        self._neural_ontology = neural_ontology  # Neural Ontology Network (lazy-loaded)
        self._embedding_engine = embedding_engine  # Embedding engine (lazy-loaded)
        self._semantic_similarity = None  # Semantic similarity (lazy-loaded)

        # Performance tracking
        self._request_count = 0
        self._total_latency_ms = 0.0

        # AI enhancement flags
        self._neural_mode_enabled = NEURAL_ONTOLOGY_AVAILABLE
        self._semantic_mode_enabled = NEURAL_ONTOLOGY_AVAILABLE

        components_status = [
            f"llm: {self._llm_service.settings.llm_provider if self._llm_service else '❌'}",
            f"neural_ontology: {'✅' if NEURAL_ONTOLOGY_AVAILABLE else '❌'}",
            f"l2r: {'✅' if L2R_AVAILABLE else '❌'}",
            f"rag: {'✅' if RAG_AVAILABLE else '❌'}"
        ]

        logger.info(
            f"UniversalDecisionEngine initialized ({', '.join(components_status)})"
        )
    
    async def discover(
        self,
        query: UniversalQuery,
        data_source: DataSourceAdapter,
    ) -> UniversalResponse:
        """
        Main discovery method - Universal across all domains.
        
        This is the revolutionary method that works with ANY domain:
        - E-commerce: Find products
        - Public procurement: Find contracts
        - Lead generation: Find prospects
        - Real estate: Find properties
        - Job market: Find candidates/jobs
        - Generic API: Find resources
        
        Args:
            query: Universal query object
            data_source: Data source adapter (any platform)
            
        Returns:
            UniversalResponse with ranked results and explanations
            
        Raises:
            ValueError: If query or data_source invalid
            RuntimeError: If critical component fails
        """
        start_time = time.perf_counter()
        query_id = str(uuid.uuid4())
        
        latency_breakdown: Dict[str, float] = {}
        
        try:
            # 1. Domain Detection (auto or hint-based)
            domain_start = time.perf_counter()
            domain_context = await self._detect_domain(query, data_source)
            latency_breakdown["domain_detection_ms"] = (
                time.perf_counter() - domain_start
            ) * 1000
            
            logger.info(
                f"Query {query_id}: Detected domain {domain_context.domain_type} "
                f"(confidence: {domain_context.confidence:.3f})"
            )
            
            # 2. Schema Inference (if needed)
            schema_start = time.perf_counter()
            schema = await self._ensure_schema(data_source)
            latency_breakdown["schema_inference_ms"] = (
                time.perf_counter() - schema_start
            ) * 1000
            
            # 3. Query Understanding & Expansion
            understanding_start = time.perf_counter()
            understood = await self._understand_query(query, domain_context, schema)
            latency_breakdown["query_understanding_ms"] = (
                time.perf_counter() - understanding_start
            ) * 1000
            
            # 4. Retrieval (delegated to adapter)
            retrieval_start = time.perf_counter()
            candidates = await data_source.retrieve(understood["search_params"])
            latency_breakdown["retrieval_ms"] = (
                time.perf_counter() - retrieval_start
            ) * 1000
            
            logger.info(
                f"Query {query_id}: Retrieved {len(candidates)} candidates"
            )
            
            # 5. Universal Ranking
            ranking_start = time.perf_counter()
            ranked = await self._rank_candidates(
                candidates=candidates,
                query=query,
                domain_context=domain_context,
                understood=understood,
            )
            latency_breakdown["ranking_ms"] = (
                time.perf_counter() - ranking_start
            ) * 1000
            
            # 6. Explainability
            if query.include_explanations:
                explain_start = time.perf_counter()
                global_explanation = await self._generate_global_explanation(
                    query=query,
                    domain=domain_context,
                    candidates_count=len(candidates),
                    results_count=len(ranked),
                )
                latency_breakdown["explanation_ms"] = (
                    time.perf_counter() - explain_start
                ) * 1000
            else:
                global_explanation = None
            
            # 7. Build response
            total_latency = (time.perf_counter() - start_time) * 1000
            
            # Calculate overall confidence
            overall_confidence = self._calculate_overall_confidence(
                domain_confidence=domain_context.confidence,
                results=ranked,
            )
            
            response = UniversalResponse(
                query_id=query_id,
                query_text=query.text,
                domain=domain_context,
                results=ranked[:query.max_results],
                total_candidates=len(candidates),
                latency_ms=total_latency,
                latency_breakdown=latency_breakdown,
                overall_confidence=overall_confidence,
                global_explanation=global_explanation,
                metadata={
                    "schema_cached": hasattr(data_source, "_cached_schema"),
                    "ontology_mode": understood.get("ontology_mode", "unknown"),
                },
            )
            
            # Update metrics
            self._request_count += 1
            self._total_latency_ms += total_latency
            
            logger.info(
                f"Query {query_id}: Completed in {total_latency:.2f}ms, "
                f"returned {len(response.results)} results"
            )
            
            return response
            
        except Exception as e:
            logger.error(
                f"Query {query_id}: Failed with error: {e}",
                exc_info=True
            )
            raise RuntimeError(f"Universal discovery failed: {e}") from e
    
    async def _detect_domain(
        self,
        query: UniversalQuery,
        data_source: DataSourceAdapter,
    ) -> DomainContext:
        """
        Detect domain from query and data source.
        
        Uses ML-based domain detector or falls back to hint.
        """
        # If hint provided, use it with high confidence
        if query.domain_hint:
            return DomainContext(
                domain_type=query.domain_hint,
                confidence=0.95,
                confidence_level=ConfidenceLevel.VERY_HIGH,
                metadata={},
                detection_method="user_hint",
                alternative_domains=[],
            )
        
        # ML-based detection (if detector available)
        if self._domain_detector:
            detected = await self._domain_detector.detect(
                query_text=query.text,
                data_source_metadata=data_source.get_metadata(),
            )
            return detected
        
        # Fallback: Generic API
        return DomainContext(
            domain_type=DomainType.GENERIC_API,
            confidence=0.6,
            confidence_level=ConfidenceLevel.MEDIUM,
            metadata={},
            detection_method="fallback",
            alternative_domains=[],
        )
    
    async def _ensure_schema(self, data_source: DataSourceAdapter) -> Dict[str, Any]:
        """
        Ensure schema is available for data source.
        
        Caches schema to avoid redundant inference.
        """
        # Check if schema already cached
        if hasattr(data_source, "_cached_schema"):
            return data_source._cached_schema  # type: ignore
        
        # Get schema from adapter
        try:
            schema = await data_source.get_schema()
            
            # Cache it
            data_source._cached_schema = schema  # type: ignore
            
            return schema
            
        except NotImplementedError:
            # Schema not available, infer if possible
            if self._schema_inferer:
                inferred = await self._schema_inferer.infer(data_source)
                data_source._cached_schema = inferred.entities  # type: ignore
                return inferred.entities
            
            # Return empty schema
            return {}
    
    async def _understand_query(
        self,
        query: UniversalQuery,
        domain_context: DomainContext,
        schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Understand query in context of domain and schema.
        
        PRODUCTION IMPLEMENTATION with LLM + RAG integration.
        
        Returns search parameters ready for adapter.
        """
        # 1. Query Expansion (using RAG if available)
        expanded_query = query.text
        expansion_terms = []
        
        if RAG_AVAILABLE and self._rag_engine is None:
            try:
                self._rag_engine = get_rag_engine()
                logger.info("✅ RAG engine loaded for query expansion")
            except Exception as e:
                logger.debug(f"RAG engine not available: {e}")
                self._rag_engine = None
        
        if self._rag_engine:
            try:
                expansion_response = await self._rag_engine.expand_query(
                    query=query.text,
                    collection_name="queries",
                    max_similar=5
                )
                
                expansion_terms = expansion_response.expanded_terms[:5]  # Top 5
                
                # Augment query with top terms (simple concatenation for now)
                if expansion_terms:
                    expanded_query = f"{query.text} {' '.join(expansion_terms[:3])}"
                
                logger.info(
                    f"Query expanded: +{len(expansion_terms)} terms "
                    f"(confidence: {expansion_response.confidence:.2f})"
                )
            except Exception as e:
                logger.debug(f"Query expansion failed: {e}")
                # Continue with original query
        
        # 2. Intent Classification (using LLM)
        intent_result = await self._llm_service.classify_intent(
            query=expanded_query,  # Use expanded query
            domain=domain_context.domain_type.value
        )
        
        logger.info(
            f"Intent classified: {intent_result.intent} "
            f"(confidence: {intent_result.confidence:.2f})"
        )
        
        # 3. Concept Extraction (Revolutionary Neural Ontology Network)
        concepts = []
        ontology_mode = "static"  # Default
        neural_concepts = []
        semantic_matches = []

        # 3a. Neural Ontology Network (Revolutionary AI)
        if NEURAL_ONTOLOGY_AVAILABLE and self._neural_mode_enabled:
            neural_start = time.perf_counter()

            # Initialize Neural Ontology Network if not loaded
            if self._neural_ontology is None:
                try:
                    self._neural_ontology = create_neural_ontology_model()
                    logger.info("🧠 Neural Ontology Network loaded")
                except Exception as e:
                    logger.warning(f"Failed to load Neural Ontology Network: {e}")
                    self._neural_ontology = None

            # Initialize Embedding Engine if not loaded
            if self._embedding_engine is None:
                try:
                    self._embedding_engine = EmbeddingEngine()
                    self._semantic_similarity = SemanticSimilarity(self._embedding_engine)
                    logger.info("🔍 Semantic Embedding Engine loaded")
                except Exception as e:
                    logger.warning(f"Failed to load Embedding Engine: {e}")
                    self._embedding_engine = None

            # Use Neural Ontology Network for concept extraction
            if self._neural_ontology:
                try:
                    # Create API specification-like structure for neural processing
                    api_spec = {
                        "query": expanded_query,
                        "domain": domain_context.domain_type.value,
                        "confidence": domain_context.confidence,
                        "intent": intent_result.intent,
                        "entities": intent_result.entities,
                        "schema": schema
                    }

                    # Track neural ontology generation
                    with track_ontology_generation(
                        platform="neural_network",
                        generation_type="dynamic",
                        confidence=domain_context.confidence,
                        duration=0.0,  # Will be updated
                        concept_count=0,  # Will be updated
                        success=True
                    ):
                        neural_concepts_raw, neural_relations = await self._neural_ontology.generate_ontology(
                            api_spec, confidence_threshold=0.7
                        )

                    # Convert neural concepts to standard format
                    neural_concepts = [
                        {
                            "name": concept.name,
                            "type": concept.concept_type,
                            "domain": concept.domain,
                            "confidence": concept.confidence,
                            "source": "neural_network"
                        }
                        for concept in neural_concepts_raw
                    ]

                    ontology_mode = "neural_ai"

                    neural_time = (time.perf_counter() - neural_start) * 1000
                    logger.info(
                        f"🧠 Neural Ontology: {len(neural_concepts)} concepts extracted "
                        f"in {neural_time:.2f}ms (mode: neural_ai)"
                    )

                except Exception as e:
                    logger.error(f"Neural Ontology generation failed: {e}")
                    neural_concepts = []

            # Use Semantic Similarity for cross-domain concept matching
            if self._semantic_similarity and expanded_query:
                try:
                    # Find similar concepts across domains
                    similar_concepts = self._semantic_similarity.find_concept_clusters(
                        [expanded_query] + expansion_terms[:5],
                        similarity_threshold=0.8,
                        min_cluster_size=2
                    )

                    # Convert to semantic matches
                    for cluster in similar_concepts[:3]:  # Top 3 clusters
                        if len(cluster) > 1:
                            for concept in cluster[1:]:  # Skip the first (original query)
                                semantic_matches.append({
                                    "source": cluster[0],
                                    "target": concept,
                                    "type": "semantic_similarity",
                                    "confidence": 0.8  # Base confidence for clusters
                                })

                    logger.info(f"🔍 Semantic Analysis: {len(semantic_matches)} cross-domain matches found")

                except Exception as e:
                    logger.debug(f"Semantic analysis failed: {e}")

        # 3b. Fallback to traditional ontology engine
        if not neural_concepts and self._ontology_engine:
            from .ontology.types import OntologyGenerationContext, OntologyMode

            ontology_context = OntologyGenerationContext(
                query=expanded_query,  # Use expanded query
                domain=domain_context.domain_type.value,
                max_concepts=10,
                min_confidence=0.6,
            )

            try:
                ontology_result = await self._ontology_engine.generate(ontology_context)
                concepts = ontology_result.concepts
                ontology_mode = ontology_result.mode_used.value if hasattr(ontology_result, 'mode_used') else "static"

                logger.info(
                    f"Traditional Ontology: {len(concepts)} concepts extracted "
                    f"(mode: {ontology_mode}, confidence: {getattr(ontology_result, 'confidence', 0.5):.2f})"
                )
            except Exception as e:
                logger.error(f"Traditional ontology generation failed: {e}")
                # Continue without concepts

        # Combine neural and traditional concepts
        if neural_concepts:
            concepts = neural_concepts + concepts  # Neural concepts take priority
            logger.info(f"✨ Combined ontology: {len(concepts)} total concepts (neural + traditional)")

        # Add semantic matches to understanding
        if semantic_matches:
            logger.info(f"🌐 Cross-domain intelligence: {len(semantic_matches)} semantic connections")
        
        # 4. Build search parameters
        # Extract keywords from concepts
        keywords = []
        for concept in concepts[:5]:  # Top 5 concepts
            if isinstance(concept, dict):
                keywords.extend(concept.get("keywords", []))
        
        # Add expansion terms to keywords
        keywords.extend(expansion_terms)
        
        understood = {
            "search_params": {
                "query": expanded_query,  # Use expanded query
                "original_query": query.text,
                "filters": {
                    **query.filters,
                    "keywords": keywords[:15] if keywords else None,  # Top 15 keywords
                },
                "limit": query.max_results * 4,  # Retrieve more for ranking
            },
            "intent": intent_result.intent,
            "intent_confidence": intent_result.confidence,
            "concepts": concepts,
            "ontology_mode": ontology_mode,
            "entities": intent_result.entities,
            "expanded_terms": expansion_terms,
            "query_expanded": len(expansion_terms) > 0,
            "neural_concepts": neural_concepts,
            "semantic_matches": semantic_matches,
            "neural_mode": ontology_mode == "neural_ai",
        }
        
        return understood
    
    async def _rank_candidates(
        self,
        candidates: List[Dict[str, Any]],
        query: UniversalQuery,
        domain_context: DomainContext,
        understood: Dict[str, Any],
    ) -> List[RankedResult]:
        """
        Rank candidates using Learning-to-Rank engine.
        
        Production implementation with ML-based ranking and fallback.
        """
        if not candidates:
            return []
        
        ranked_results: List[RankedResult] = []
        
        # Load L2R model if available and not yet loaded
        if L2R_AVAILABLE and self._ranker is None:
            try:
                self._ranker = get_l2r_model()
                if self._ranker:
                    logger.info("✅ Learning-to-Rank model loaded")
            except Exception as e:
                logger.warning(f"Failed to load L2R model: {e}, using fallback")
                self._ranker = None
        
        # Prepare enhanced query context for ranking
        query_context = {
            "domain_confidence": domain_context.confidence,
            "intent_match": understood.get("intent_match", 0.5),
            "budget": query.filters.get("budget") if query.filters else None,
            "neural_mode": understood.get("neural_mode", False),
            "concept_count": len(understood.get("concepts", [])),
            "semantic_matches": len(understood.get("semantic_matches", [])),
            "ontology_mode": understood.get("ontology_mode", "static"),
        }
        
        # Use L2R model or fallback
        if self._ranker and L2R_AVAILABLE:
            try:
                # Use Learning-to-Rank model
                ranking_response = self._ranker.rank(
                    query=query.text,
                    candidates=candidates,
                    query_context=query_context,
                    top_k=query.max_results
                )
                
                # Convert to RankedResult format
                for ranking_result in ranking_response.ranked_items:
                    # Find original candidate
                    candidate = next(
                        (c for c in candidates if c.get("id") == ranking_result.item_id),
                        candidates[ranking_result.rank - 1] if ranking_result.rank <= len(candidates) else candidates[0]
                    )
                    
                    result = RankedResult(
                        id=ranking_result.item_id,
                        score=ranking_result.score,
                        rank=ranking_result.rank,
                        title=candidate.get("title", "Untitled"),
                        description=candidate.get("description"),
                        url=candidate.get("url"),
                        image_url=candidate.get("image_url") or candidate.get("image"),
                        domain_specific_data=candidate,
                        features=ranking_result.features or {},
                    )
                    
                    ranked_results.append(result)
                
                logger.info(
                    f"Ranked {len(ranked_results)} results using L2R "
                    f"(latency: {ranking_response.latency_ms:.2f}ms, "
                    f"top score: {ranked_results[0].score if ranked_results else 0:.3f})"
                )
                
                return ranked_results
                
            except Exception as e:
                logger.error(f"L2R ranking failed: {e}, using fallback")
                # Fall through to fallback
        
        # Enhanced Fallback: Semantic similarity + text match
        logger.debug("Using enhanced fallback ranking (semantic + text matching)")

        query_lower = query.text.lower()
        neural_concepts = understood.get("neural_concepts", [])
        semantic_matches = understood.get("semantic_matches", [])

        for idx, candidate in enumerate(candidates):
            title = str(candidate.get("title", "")).lower()
            description = str(candidate.get("description", "")).lower()
            combined_text = f"{title} {description}"

            # Base relevance score
            score = 0.4

            # 1. Text matching (basic)
            if query_lower in title:
                score += 0.25
            if query_lower in description:
                score += 0.15

            # 2. Neural concept matching (if available)
            if neural_concepts and self._semantic_similarity:
                try:
                    # Check semantic similarity with neural concepts
                    concept_similarities = []
                    for concept in neural_concepts[:5]:  # Top 5 neural concepts
                        concept_name = concept.get("name", "").lower()
                        if concept_name:
                            # Simple containment check for now
                            if concept_name in combined_text or any(word in combined_text for word in concept_name.split()):
                                concept_similarities.append(concept.get("confidence", 0.7))

                    if concept_similarities:
                        neural_boost = sum(concept_similarities) / len(concept_similarities) * 0.2
                        score += neural_boost
                        logger.debug(f"Neural boost for candidate {idx}: +{neural_boost:.3f}")

                except Exception as e:
                    logger.debug(f"Neural concept matching failed for candidate {idx}: {e}")

            # 3. Semantic cross-domain matching
            if semantic_matches:
                try:
                    for match in semantic_matches[:3]:  # Top 3 semantic matches
                        target_concept = match.get("target", "").lower()
                        if target_concept and target_concept in combined_text:
                            semantic_boost = match.get("confidence", 0.8) * 0.15
                            score += semantic_boost
                            logger.debug(f"Semantic boost for candidate {idx}: +{semantic_boost:.3f}")

                except Exception as e:
                    logger.debug(f"Semantic matching failed for candidate {idx}: {e}")

            # 4. Domain-specific boost
            if query_context.get("neural_mode"):
                score += 0.05  # Slight boost for neural mode

            if query_context.get("concept_count", 0) > 5:
                score += 0.03  # Boost for rich concept extraction

            # Normalize score
            score = min(score, 1.0)

            # Enhanced features tracking
            features = {
                "basic_match": min(score, 0.6),
                "method": "enhanced_fallback",
                "neural_mode": query_context.get("neural_mode", False),
                "concept_count": query_context.get("concept_count", 0),
                "semantic_matches": query_context.get("semantic_matches", 0),
                "ontology_mode": query_context.get("ontology_mode", "static")
            }

            result = RankedResult(
                id=str(candidate.get("id", f"candidate_{idx}")),
                score=score,
                rank=idx + 1,  # Will be reordered
                title=candidate.get("title", "Untitled"),
                description=candidate.get("description"),
                url=candidate.get("url"),
                image_url=candidate.get("image_url") or candidate.get("image"),
                domain_specific_data=candidate,
                features=features,
            )

            ranked_results.append(result)
        
        # Sort by score
        ranked_results.sort(key=lambda r: r.score, reverse=True)
        
        # Update ranks
        for idx, result in enumerate(ranked_results):
            result.rank = idx + 1
        
        neural_mode_text = "🧠 neural-enhanced" if query_context.get("neural_mode") else "basic"
        logger.info(
            f"Ranked {len(ranked_results)} results using enhanced fallback ({neural_mode_text}) "
            f"(top score: {ranked_results[0].score if ranked_results else 0:.3f})"
        )
        
        return ranked_results
    
    async def _generate_global_explanation(
        self,
        query: UniversalQuery,
        domain: DomainContext,
        candidates_count: int,
        results_count: int,
    ) -> ExplanationNode:
        """Generate global explanation for the response."""
        return ExplanationNode(
            component="universal_engine",
            reason=(
                f"Analyzed {candidates_count} candidates in {domain.domain_type.value} domain, "
                f"selected top {results_count} results based on relevance and quality."
            ),
            confidence=domain.confidence,
            evidence={
                "domain_type": domain.domain_type.value,
                "candidates_analyzed": candidates_count,
                "results_returned": results_count,
            },
            children=[],
        )
    
    def _calculate_overall_confidence(
        self,
        domain_confidence: float,
        results: List[RankedResult],
    ) -> float:
        """Calculate overall confidence for the response."""
        if not results:
            return 0.0
        
        # Average of domain confidence and top result scores
        top_scores = [r.score for r in results[:3]]  # Top 3
        avg_top_score = sum(top_scores) / len(top_scores) if top_scores else 0.0
        
        overall = (domain_confidence * 0.4) + (avg_top_score * 0.6)
        
        return round(overall, 3)

    def enable_neural_ontology(self, enabled: bool = True) -> None:
        """Enable or disable Neural Ontology Network features."""
        if not NEURAL_ONTOLOGY_AVAILABLE and enabled:
            logger.warning("Neural Ontology Network not available - cannot enable")
            return

        self._neural_mode_enabled = enabled
        mode_text = "enabled" if enabled else "disabled"
        logger.info(f"🧠 Neural Ontology Network {mode_text}")

    def enable_semantic_analysis(self, enabled: bool = True) -> None:
        """Enable or disable semantic similarity analysis."""
        if not NEURAL_ONTOLOGY_AVAILABLE and enabled:
            logger.warning("Semantic analysis not available - cannot enable")
            return

        self._semantic_mode_enabled = enabled
        mode_text = "enabled" if enabled else "disabled"
        logger.info(f"🔍 Semantic Analysis {mode_text}")

    def get_ai_status(self) -> Dict[str, Any]:
        """Get AI enhancement status."""
        return {
            "neural_ontology_available": NEURAL_ONTOLOGY_AVAILABLE,
            "neural_mode_enabled": self._neural_mode_enabled,
            "semantic_mode_enabled": self._semantic_mode_enabled,
            "neural_ontology_loaded": self._neural_ontology is not None,
            "embedding_engine_loaded": self._embedding_engine is not None,
            "l2r_available": L2R_AVAILABLE,
            "rag_available": RAG_AVAILABLE
        }

    def get_metrics(self) -> Dict[str, Any]:
        """Get engine performance metrics with AI enhancement tracking."""
        avg_latency = (
            self._total_latency_ms / self._request_count
            if self._request_count > 0
            else 0.0
        )

        base_metrics = {
            "total_requests": self._request_count,
            "average_latency_ms": round(avg_latency, 2),
            "total_latency_ms": round(self._total_latency_ms, 2),
        }

        # Add AI enhancement metrics
        ai_metrics = self.get_ai_status()

        return {**base_metrics, "ai_enhancements": ai_metrics}


__all__ = ["UniversalDecisionEngine"]

