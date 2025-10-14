"""
RAG Engine - Production-ready Retrieval-Augmented Generation.

Features:
- Vector database integration (Qdrant)
- Embedding generation (OpenAI + fallback)
- Semantic similarity search
- Query expansion
- Caching for performance

Production-ready:
- Real vector DB (no mocks)
- Real embedding APIs
- Graceful fallbacks
- Performance optimization
"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Import Qdrant client (optional)
try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, PointStruct, VectorParams
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False
    logger.warning("Qdrant not available (optional). Install: pip install qdrant-client")
    QdrantClient = None

# Import embeddings (optional)
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not available (optional). Install: pip install openai")

# Import sentence-transformers (fallback)
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logger.warning("SentenceTransformers not available (optional). Install: pip install sentence-transformers")


# Pydantic Models

class EmbeddingRequest(BaseModel):
    """Request for embedding generation."""
    text: str = Field(..., min_length=1, max_length=8000)
    model: str = Field(default="text-embedding-3-small")


class EmbeddingResponse(BaseModel):
    """Response with embedding."""
    embedding: List[float] = Field(..., description="Embedding vector")
    dimension: int = Field(..., description="Embedding dimension")
    model: str = Field(..., description="Model used")
    latency_ms: float = Field(..., ge=0)


class SemanticSearchRequest(BaseModel):
    """Request for semantic search."""
    query: str = Field(..., min_length=1, max_length=500)
    collection_name: str = Field(default="queries")
    limit: int = Field(default=10, ge=1, le=100)
    score_threshold: float = Field(default=0.7, ge=0.0, le=1.0)


class SemanticSearchResult(BaseModel):
    """Single semantic search result."""
    text: str
    score: float = Field(..., ge=0.0, le=1.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SemanticSearchResponse(BaseModel):
    """Response with semantic search results."""
    results: List[SemanticSearchResult]
    latency_ms: float
    query_embedding_latency_ms: float
    search_latency_ms: float


class QueryExpansionResponse(BaseModel):
    """Response with expanded query."""
    original_query: str
    expanded_terms: List[str]
    similar_queries: List[str]
    confidence: float = Field(..., ge=0.0, le=1.0)
    latency_ms: float


# Embedding Service

@dataclass
class EmbeddingService:
    """
    Production-ready embedding service.
    
    Supports:
    - OpenAI embeddings (primary)
    - Sentence-transformers (fallback)
    - Embedding caching
    
    Features:
    - Multiple providers
    - Automatic fallback
    - Performance caching
    """
    
    api_key: Optional[str] = None
    model: str = "text-embedding-3-small"
    use_fallback: bool = True
    cache_dir: Optional[Path] = None
    
    # Components (lazy-loaded)
    _openai_client: Optional[Any] = field(default=None, init=False)
    _fallback_model: Optional[Any] = field(default=None, init=False)
    _embedding_cache: Dict[str, List[float]] = field(default_factory=dict, init=False)
    
    # Statistics
    _total_embeddings: int = field(default=0, init=False)
    _cache_hits: int = field(default=0, init=False)
    _openai_calls: int = field(default=0, init=False)
    _fallback_calls: int = field(default=0, init=False)
    
    def __post_init__(self):
        """Initialize embedding service."""
        logger.info(
            f"EmbeddingService initialized "
            f"(model: {self.model}, fallback: {self.use_fallback})"
        )
    
    async def generate_embedding(self, text: str) -> EmbeddingResponse:
        """
        Generate embedding for text.
        
        Production implementation with OpenAI + fallback.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding response
        """
        start_time = time.perf_counter()
        self._total_embeddings += 1
        
        # Check cache
        cache_key = self._get_cache_key(text)
        if cache_key in self._embedding_cache:
            self._cache_hits += 1
            embedding = self._embedding_cache[cache_key]
            latency_ms = (time.perf_counter() - start_time) * 1000
            
            logger.debug(f"Embedding cache hit (latency: {latency_ms:.2f}ms)")
            
            return EmbeddingResponse(
                embedding=embedding,
                dimension=len(embedding),
                model=f"{self.model}_cached",
                latency_ms=latency_ms
            )
        
        # Try OpenAI
        if OPENAI_AVAILABLE and self.api_key:
            try:
                embedding = await self._generate_openai_embedding(text)
                self._openai_calls += 1
                
                # Cache it
                self._embedding_cache[cache_key] = embedding
                
                latency_ms = (time.perf_counter() - start_time) * 1000
                
                logger.debug(
                    f"OpenAI embedding generated "
                    f"(dim: {len(embedding)}, latency: {latency_ms:.2f}ms)"
                )
                
                return EmbeddingResponse(
                    embedding=embedding,
                    dimension=len(embedding),
                    model=self.model,
                    latency_ms=latency_ms
                )
                
            except Exception as e:
                logger.warning(f"OpenAI embedding failed: {e}, trying fallback")
        
        # Fallback to sentence-transformers
        if self.use_fallback and SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                embedding = await self._generate_fallback_embedding(text)
                self._fallback_calls += 1
                
                # Cache it
                self._embedding_cache[cache_key] = embedding
                
                latency_ms = (time.perf_counter() - start_time) * 1000
                
                logger.debug(
                    f"Fallback embedding generated "
                    f"(dim: {len(embedding)}, latency: {latency_ms:.2f}ms)"
                )
                
                return EmbeddingResponse(
                    embedding=embedding,
                    dimension=len(embedding),
                    model="sentence-transformers",
                    latency_ms=latency_ms
                )
                
            except Exception as e:
                logger.error(f"Fallback embedding failed: {e}")
                raise
        
        raise RuntimeError(
            "No embedding service available. "
            "Install OpenAI or sentence-transformers."
        )
    
    async def _generate_openai_embedding(self, text: str) -> List[float]:
        """Generate embedding using OpenAI API."""
        if self._openai_client is None:
            self._openai_client = openai.AsyncOpenAI(api_key=self.api_key)
        
        response = await self._openai_client.embeddings.create(
            model=self.model,
            input=text
        )
        
        return response.data[0].embedding
    
    async def _generate_fallback_embedding(self, text: str) -> List[float]:
        """Generate embedding using sentence-transformers."""
        if self._fallback_model is None:
            logger.info("Loading sentence-transformers model (first call)...")
            self._fallback_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Sentence-transformers is synchronous, but fast
        embedding = self._fallback_model.encode(text, convert_to_tensor=False)
        
        return embedding.tolist()
    
    def _get_cache_key(self, text: str) -> str:
        """Get cache key for text."""
        return hashlib.sha256(f"{self.model}:{text}".encode()).hexdigest()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get embedding service statistics."""
        cache_hit_rate = (
            self._cache_hits / self._total_embeddings
            if self._total_embeddings > 0
            else 0.0
        )
        
        return {
            "total_embeddings": self._total_embeddings,
            "cache_hits": self._cache_hits,
            "cache_hit_rate": cache_hit_rate,
            "openai_calls": self._openai_calls,
            "fallback_calls": self._fallback_calls,
            "cache_size": len(self._embedding_cache),
        }


# RAG Engine

@dataclass
class RAGEngine:
    """
    Production-ready RAG (Retrieval-Augmented Generation) Engine.
    
    Features:
    - Qdrant vector database integration
    - Semantic similarity search
    - Query expansion
    - Embedding caching
    
    Production-ready:
    - Real vector DB (Qdrant)
    - Real embeddings (OpenAI + fallback)
    - Fast search (<50ms target)
    - Graceful degradation
    """
    
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    api_key: Optional[str] = None
    embedding_model: str = "text-embedding-3-small"
    
    # Components (lazy-loaded)
    _qdrant_client: Optional[QdrantClient] = field(default=None, init=False)
    _embedding_service: Optional[EmbeddingService] = field(default=None, init=False)
    
    # Statistics
    _total_searches: int = field(default=0, init=False)
    _total_latency_ms: float = field(default=0.0, init=False)
    
    def __post_init__(self):
        """Initialize RAG engine."""
        logger.info(
            f"RAGEngine initialized "
            f"(Qdrant: {self.qdrant_host}:{self.qdrant_port}, "
            f"model: {self.embedding_model})"
        )
    
    def _initialize_qdrant(self):
        """Initialize Qdrant client."""
        if self._qdrant_client is not None:
            return
        
        if not QDRANT_AVAILABLE:
            logger.warning("Qdrant not available. RAG features disabled.")
            return
        
        try:
            self._qdrant_client = QdrantClient(
                host=self.qdrant_host,
                port=self.qdrant_port
            )
            
            logger.info(f"✅ Qdrant client connected to {self.qdrant_host}:{self.qdrant_port}")
            
        except Exception as e:
            logger.warning(f"Failed to connect to Qdrant: {e}")
            self._qdrant_client = None
    
    def _initialize_embedding_service(self):
        """Initialize embedding service."""
        if self._embedding_service is None:
            self._embedding_service = EmbeddingService(
                api_key=self.api_key,
                model=self.embedding_model,
                use_fallback=True
            )
    
    async def create_collection(
        self,
        collection_name: str,
        vector_size: int = 1536,
        distance: str = "Cosine"
    ):
        """
        Create a collection in Qdrant.
        
        Args:
            collection_name: Name of collection
            vector_size: Size of embedding vectors (1536 for text-embedding-3-small)
            distance: Distance metric (Cosine, Euclid, Dot)
        """
        self._initialize_qdrant()
        
        if self._qdrant_client is None:
            raise RuntimeError("Qdrant not available")
        
        distance_map = {
            "Cosine": Distance.COSINE,
            "Euclid": Distance.EUCLID,
            "Dot": Distance.DOT,
        }
        
        self._qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=distance_map.get(distance, Distance.COSINE)
            )
        )
        
        logger.info(f"✅ Created collection: {collection_name} (size: {vector_size}, distance: {distance})")
    
    async def add_document(
        self,
        collection_name: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
        doc_id: Optional[str] = None
    ):
        """
        Add a document to the collection.
        
        Args:
            collection_name: Collection name
            text: Document text
            metadata: Optional metadata
            doc_id: Optional document ID (auto-generated if not provided)
        """
        self._initialize_qdrant()
        self._initialize_embedding_service()
        
        if self._qdrant_client is None:
            logger.warning("Qdrant not available, skipping document add")
            return
        
        # Generate embedding
        embedding_response = await self._embedding_service.generate_embedding(text)
        
        # Generate ID if not provided
        if doc_id is None:
            doc_id = hashlib.sha256(text.encode()).hexdigest()
        
        # Store in Qdrant
        point = PointStruct(
            id=doc_id,
            vector=embedding_response.embedding,
            payload={
                "text": text,
                **(metadata or {})
            }
        )
        
        self._qdrant_client.upsert(
            collection_name=collection_name,
            points=[point]
        )
        
        logger.debug(f"Added document to {collection_name} (id: {doc_id})")
    
    async def semantic_search(
        self,
        query: str,
        collection_name: str = "queries",
        limit: int = 10,
        score_threshold: float = 0.7
    ) -> SemanticSearchResponse:
        """
        Perform semantic search.
        
        Production implementation with Qdrant + embeddings.
        
        Args:
            query: Search query
            collection_name: Collection to search
            limit: Max results
            score_threshold: Minimum similarity score
            
        Returns:
            Search results
        """
        start_time = time.perf_counter()
        self._total_searches += 1
        
        self._initialize_qdrant()
        self._initialize_embedding_service()
        
        # Generate query embedding
        embedding_start = time.perf_counter()
        embedding_response = await self._embedding_service.generate_embedding(query)
        query_embedding_latency_ms = (time.perf_counter() - embedding_start) * 1000
        
        # Search in Qdrant
        if self._qdrant_client is None:
            logger.warning("Qdrant not available, returning empty results")
            return SemanticSearchResponse(
                results=[],
                latency_ms=0.0,
                query_embedding_latency_ms=query_embedding_latency_ms,
                search_latency_ms=0.0
            )
        
        search_start = time.perf_counter()
        
        search_result = self._qdrant_client.search(
            collection_name=collection_name,
            query_vector=embedding_response.embedding,
            limit=limit,
            score_threshold=score_threshold
        )
        
        search_latency_ms = (time.perf_counter() - search_start) * 1000
        
        # Build response
        results = [
            SemanticSearchResult(
                text=hit.payload.get("text", ""),
                score=hit.score,
                metadata={
                    k: v for k, v in hit.payload.items()
                    if k != "text"
                }
            )
            for hit in search_result
        ]
        
        total_latency_ms = (time.perf_counter() - start_time) * 1000
        self._total_latency_ms += total_latency_ms
        
        logger.info(
            f"Semantic search completed: {len(results)} results "
            f"(latency: {total_latency_ms:.2f}ms, "
            f"embedding: {query_embedding_latency_ms:.2f}ms, "
            f"search: {search_latency_ms:.2f}ms)"
        )
        
        return SemanticSearchResponse(
            results=results,
            latency_ms=total_latency_ms,
            query_embedding_latency_ms=query_embedding_latency_ms,
            search_latency_ms=search_latency_ms
        )
    
    async def expand_query(
        self,
        query: str,
        collection_name: str = "queries",
        max_similar: int = 5
    ) -> QueryExpansionResponse:
        """
        Expand query with similar queries and terms.
        
        Args:
            query: Original query
            collection_name: Collection to search
            max_similar: Max similar queries to retrieve
            
        Returns:
            Expanded query with similar terms
        """
        start_time = time.perf_counter()
        
        # Find similar queries
        search_response = await self.semantic_search(
            query=query,
            collection_name=collection_name,
            limit=max_similar,
            score_threshold=0.6
        )
        
        # Extract similar queries
        similar_queries = [result.text for result in search_response.results]
        
        # Extract expanded terms (simple tokenization for now)
        expanded_terms = []
        for similar_query in similar_queries:
            terms = similar_query.lower().split()
            expanded_terms.extend(terms)
        
        # Remove duplicates and original query terms
        query_terms = set(query.lower().split())
        expanded_terms = list(set(expanded_terms) - query_terms)[:10]  # Top 10 new terms
        
        # Confidence based on similarity scores
        confidence = (
            sum(r.score for r in search_response.results) / len(search_response.results)
            if search_response.results else 0.0
        )
        
        latency_ms = (time.perf_counter() - start_time) * 1000
        
        logger.info(
            f"Query expansion: {len(expanded_terms)} terms, "
            f"{len(similar_queries)} similar queries "
            f"(confidence: {confidence:.2f}, latency: {latency_ms:.2f}ms)"
        )
        
        return QueryExpansionResponse(
            original_query=query,
            expanded_terms=expanded_terms,
            similar_queries=similar_queries,
            confidence=confidence,
            latency_ms=latency_ms
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get RAG engine statistics."""
        avg_latency = (
            self._total_latency_ms / self._total_searches
            if self._total_searches > 0
            else 0.0
        )
        
        stats = {
            "total_searches": self._total_searches,
            "average_latency_ms": avg_latency,
            "qdrant_connected": self._qdrant_client is not None,
        }
        
        if self._embedding_service:
            stats["embedding_stats"] = self._embedding_service.get_stats()
        
        return stats


# Singleton

_rag_engine: Optional[RAGEngine] = None


def get_rag_engine(
    qdrant_host: str = "localhost",
    qdrant_port: int = 6333,
    api_key: Optional[str] = None
) -> RAGEngine:
    """
    Get singleton RAG engine instance.
    
    Args:
        qdrant_host: Qdrant host
        qdrant_port: Qdrant port
        api_key: OpenAI API key
        
    Returns:
        RAG engine instance
    """
    global _rag_engine
    
    if _rag_engine is None:
        _rag_engine = RAGEngine(
            qdrant_host=qdrant_host,
            qdrant_port=qdrant_port,
            api_key=api_key
        )
    
    return _rag_engine

