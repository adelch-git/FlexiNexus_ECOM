"""
RAG Engine - Production-Grade Retrieval-Augmented Generation with Qdrant.

THE BREAKTHROUGH: Replace mock JSON with real vector database + embeddings
for semantic search and context retrieval.

Components:
- QdrantRAGEngine: Vector database client + semantic search
- DocumentProcessor: Chunking + embedding generation
- ContextRetriever: Retrieve relevant context for LLM reasoning
- DocumentIngestion: Batch ingestion pipeline

Tech Stack:
- Qdrant: Production vector database
- sentence-transformers: Real embeddings (all-MiniLM-L6-v2)
- Chunking: Semantic text splitting
"""

from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime
import logging

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import (
        Distance,
        VectorParams,
        PointStruct,
        Filter,
        FieldCondition,
        MatchValue,
        SearchRequest,
    )
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False
    logger.warning("Qdrant not available - install: pip install qdrant-client")

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logger.warning("sentence-transformers not available - install: pip install sentence-transformers")

from ..utils.cache import TTLCache

logger = logging.getLogger(__name__)


@dataclass
class Document:
    """A document to be indexed in RAG system."""
    id: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None


@dataclass
class SearchResult:
    """Result from semantic search."""
    document_id: str
    content: str
    score: float  # Similarity score (0-1)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RAGContext:
    """Retrieved context for LLM reasoning."""
    query: str
    relevant_documents: List[SearchResult]
    context_text: str  # Concatenated relevant docs
    total_documents: int
    retrieval_time_ms: float


class DocumentProcessor:
    """Process documents: chunking + embedding generation."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        chunk_size: int = 512,
        chunk_overlap: int = 50
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        if SENTENCE_TRANSFORMERS_AVAILABLE:
            self.model = SentenceTransformer(model_name)
            self.embedding_dim = self.model.get_sentence_embedding_dimension()
            logger.info(f"Loaded embedding model: {model_name} (dim={self.embedding_dim})")
        else:
            self.model = None
            self.embedding_dim = 384  # Default for all-MiniLM-L6-v2
            logger.warning("SentenceTransformer not available - embeddings will be None")

    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks for better retrieval.

        Uses simple character-based chunking with overlap.
        For production, could use semantic chunking with langchain.
        """
        if not text:
            return []

        chunks = []
        start = 0

        while start < len(text):
            end = start + self.chunk_size

            # Find natural breakpoint (sentence end)
            if end < len(text):
                # Look for period, question mark, or exclamation point
                for sep in ['. ', '? ', '! ', '\n\n']:
                    pos = text.rfind(sep, start, end)
                    if pos != -1:
                        end = pos + len(sep)
                        break

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - self.chunk_overlap

        logger.debug(f"Chunked text ({len(text)} chars) into {len(chunks)} chunks")
        return chunks

    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding vector for text."""
        if not self.model:
            return None

        try:
            embedding = self.model.encode(text, normalize_embeddings=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            return None

    def batch_generate_embeddings(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Generate embeddings for multiple texts (faster)."""
        if not self.model:
            return [None] * len(texts)

        try:
            embeddings = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=True)
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            logger.error(f"Failed to batch generate embeddings: {e}")
            return [None] * len(texts)

    def process_document(self, content: str, doc_id: Optional[str] = None) -> List[Document]:
        """
        Process a document: chunk + generate embeddings.

        Returns list of Document objects (one per chunk).
        """
        if not doc_id:
            # Generate doc_id from content hash
            doc_id = hashlib.md5(content.encode()).hexdigest()[:16]

        # Chunk text
        chunks = self.chunk_text(content)

        # Generate embeddings
        embeddings = self.batch_generate_embeddings(chunks)

        # Create Document objects
        documents = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            doc = Document(
                id=f"{doc_id}_{i}",
                content=chunk,
                embedding=embedding,
                metadata={
                    'parent_doc_id': doc_id,
                    'chunk_index': i,
                    'total_chunks': len(chunks),
                    'created_at': datetime.utcnow().isoformat()
                }
            )
            documents.append(doc)

        logger.info(f"Processed document {doc_id}: {len(chunks)} chunks, {len(embeddings)} embeddings")
        return documents


class QdrantRAGEngine:
    """Production RAG Engine with Qdrant vector database."""

    def __init__(
        self,
        collection_name: str = "flexinexus_docs",
        qdrant_url: str = "http://localhost:6333",
        qdrant_api_key: Optional[str] = None,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        cache_ttl: int = 1800
    ):
        self.collection_name = collection_name

        # Document processor
        self.processor = DocumentProcessor(model_name=embedding_model)

        # Qdrant client
        if QDRANT_AVAILABLE:
            self.client = QdrantClient(
                url=qdrant_url,
                api_key=qdrant_api_key,
                timeout=30.0
            )
            logger.info(f"Connected to Qdrant at {qdrant_url}")

            # Ensure collection exists
            self._ensure_collection_exists()
        else:
            self.client = None
            logger.warning("Qdrant not available - RAG engine will not work")

        # Cache for search results
        self._cache: TTLCache[str, List[SearchResult]] = TTLCache(default_ttl=cache_ttl, max_items=1000)

    def _ensure_collection_exists(self):
        """Create collection if it doesn't exist."""
        try:
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]

            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.processor.embedding_dim,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created Qdrant collection: {self.collection_name}")
            else:
                logger.info(f"Qdrant collection exists: {self.collection_name}")
        except Exception as e:
            logger.error(f"Failed to ensure collection exists: {e}")

    async def ingest_document(
        self,
        content: str,
        doc_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Ingest a single document into RAG system.

        Returns number of chunks indexed.
        """
        if not self.client:
            logger.warning("Qdrant not available - skipping ingestion")
            return 0

        # Process document (chunk + embed)
        documents = self.processor.process_document(content, doc_id)

        # Add custom metadata
        if metadata:
            for doc in documents:
                doc.metadata.update(metadata)

        # Index in Qdrant
        points = []
        for doc in documents:
            if doc.embedding is None:
                logger.warning(f"Skipping document {doc.id} - no embedding")
                continue

            point = PointStruct(
                id=doc.id,
                vector=doc.embedding,
                payload={
                    'content': doc.content,
                    **doc.metadata
                }
            )
            points.append(point)

        if points:
            try:
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=points
                )
                logger.info(f"Indexed {len(points)} chunks for document {doc_id}")
            except Exception as e:
                logger.error(f"Failed to index documents: {e}")
                return 0

        return len(points)

    async def batch_ingest_documents(
        self,
        documents: List[Tuple[str, Optional[str], Optional[Dict[str, Any]]]]
    ) -> int:
        """
        Batch ingest multiple documents.

        Args:
            documents: List of (content, doc_id, metadata) tuples

        Returns:
            Total number of chunks indexed
        """
        total_indexed = 0

        for content, doc_id, metadata in documents:
            indexed = await self.ingest_document(content, doc_id, metadata)
            total_indexed += indexed

        logger.info(f"Batch ingestion complete: {total_indexed} total chunks indexed")
        return total_indexed

    async def search(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """
        Semantic search for relevant documents.

        Args:
            query: Search query
            top_k: Number of results to return
            filter_metadata: Optional metadata filters

        Returns:
            List of SearchResult objects
        """
        if not self.client:
            logger.warning("Qdrant not available - returning empty results")
            return []

        # Check cache
        cache_key = f"{query}:{top_k}:{filter_metadata}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            logger.debug(f"Cache hit for query: {query[:50]}...")
            return cached

        # Generate query embedding
        query_embedding = self.processor.generate_embedding(query)
        if query_embedding is None:
            logger.error("Failed to generate query embedding")
            return []

        # Build filter (if provided)
        search_filter = None
        if filter_metadata:
            conditions = [
                FieldCondition(key=key, match=MatchValue(value=value))
                for key, value in filter_metadata.items()
            ]
            search_filter = Filter(must=conditions)

        # Search in Qdrant
        try:
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=top_k,
                query_filter=search_filter
            )

            # Convert to SearchResult objects
            results = []
            for hit in search_results:
                result = SearchResult(
                    document_id=hit.id,
                    content=hit.payload.get('content', ''),
                    score=hit.score,
                    metadata={k: v for k, v in hit.payload.items() if k != 'content'}
                )
                results.append(result)

            # Cache results
            self._cache.set(cache_key, results)

            logger.info(f"Search returned {len(results)} results for query: {query[:50]}...")
            return results

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

    async def retrieve_context(
        self,
        query: str,
        top_k: int = 3,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> RAGContext:
        """
        Retrieve context for LLM reasoning.

        This is the main method used by LLM clients to get relevant context.
        """
        import time
        start_time = time.time()

        # Semantic search
        results = await self.search(query, top_k=top_k, filter_metadata=filter_metadata)

        # Concatenate context
        context_parts = []
        for i, result in enumerate(results, 1):
            context_parts.append(f"[Document {i}] (score: {result.score:.3f})\n{result.content}")

        context_text = "\n\n".join(context_parts)

        retrieval_time_ms = (time.time() - start_time) * 1000

        rag_context = RAGContext(
            query=query,
            relevant_documents=results,
            context_text=context_text,
            total_documents=len(results),
            retrieval_time_ms=retrieval_time_ms
        )

        logger.info(f"Retrieved context: {len(results)} docs in {retrieval_time_ms:.2f}ms")
        return rag_context

    def delete_document(self, doc_id: str) -> bool:
        """Delete document and all its chunks from index."""
        if not self.client:
            return False

        try:
            # Delete all chunks with parent_doc_id = doc_id
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[FieldCondition(key='parent_doc_id', match=MatchValue(value=doc_id))]
                )
            )
            logger.info(f"Deleted document: {doc_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete document {doc_id}: {e}")
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the collection."""
        if not self.client:
            return {}

        try:
            info = self.client.get_collection(self.collection_name)
            return {
                'collection_name': self.collection_name,
                'vectors_count': info.vectors_count,
                'points_count': info.points_count,
                'status': info.status.value,
                'optimizer_status': info.optimizer_status.ok,
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {}


# Factory function
def create_rag_engine(
    collection_name: str = "flexinexus_docs",
    qdrant_url: Optional[str] = None,
    qdrant_api_key: Optional[str] = None
) -> QdrantRAGEngine:
    """Create RAG engine with default or custom config."""
    import os

    qdrant_url = qdrant_url or os.getenv("QDRANT_URL", "http://localhost:6333")
    qdrant_api_key = qdrant_api_key or os.getenv("QDRANT_API_KEY")

    return QdrantRAGEngine(
        collection_name=collection_name,
        qdrant_url=qdrant_url,
        qdrant_api_key=qdrant_api_key
    )


__all__ = [
    'QdrantRAGEngine',
    'DocumentProcessor',
    'Document',
    'SearchResult',
    'RAGContext',
    'create_rag_engine'
]
