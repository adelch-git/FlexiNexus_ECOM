"""
Embedding Engine - Advanced Semantic Similarity and Vector Search

This module provides state-of-the-art semantic embeddings for:
1. API concept similarity
2. Cross-domain knowledge transfer
3. Semantic search and retrieval
4. Ontology alignment and mapping

Uses transformer-based models optimized for API domain knowledge.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer
from sentence_transformers import SentenceTransformer
from typing import Dict, List, Tuple, Optional, Any, Union
import numpy as np
from dataclasses import dataclass
import logging
from pathlib import Path
import pickle
import faiss
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


@dataclass
class SemanticMatch:
    """Represents a semantic match between concepts."""
    source: str
    target: str
    similarity: float
    embedding_distance: float
    semantic_type: str  # exact, partial, conceptual, cross_domain
    confidence: float


@dataclass
class ConceptVector:
    """Vector representation of an API concept."""
    concept_id: str
    text: str
    domain: str
    concept_type: str
    embedding: np.ndarray
    metadata: Dict[str, Any] = None


class APIEmbeddingModel(nn.Module):
    """
    Specialized embedding model fine-tuned for API concepts.

    Built on top of transformer models with domain-specific fine-tuning
    for better API concept understanding.
    """

    def __init__(
        self,
        base_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        embedding_dim: int = 384,
        num_domains: int = 20,
        dropout: float = 0.1
    ):
        super().__init__()
        self.embedding_dim = embedding_dim

        # Load pre-trained transformer
        self.transformer = AutoModel.from_pretrained(base_model)
        self.tokenizer = AutoTokenizer.from_pretrained(base_model)

        # Domain-specific adaptation layers
        self.domain_adapter = nn.Sequential(
            nn.Linear(self.transformer.config.hidden_size, embedding_dim),
            nn.LayerNorm(embedding_dim),
            nn.Dropout(dropout)
        )

        # Domain classification head
        self.domain_classifier = nn.Sequential(
            nn.Linear(embedding_dim, embedding_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(embedding_dim // 2, num_domains)
        )

        # Concept type classifier
        self.concept_type_classifier = nn.Sequential(
            nn.Linear(embedding_dim, embedding_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(embedding_dim // 2, 10)  # endpoint, parameter, response, etc.
        )

    def forward(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor
    ) -> Dict[str, torch.Tensor]:
        """
        Forward pass of the embedding model.

        Args:
            input_ids: Tokenized input [batch_size, seq_len]
            attention_mask: Attention mask [batch_size, seq_len]

        Returns:
            Dictionary containing embeddings and predictions
        """
        # Transformer forward pass
        transformer_outputs = self.transformer(
            input_ids=input_ids,
            attention_mask=attention_mask
        )

        # Mean pooling over sequence
        token_embeddings = transformer_outputs.last_hidden_state
        input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
        pooled_embeddings = torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(
            input_mask_expanded.sum(1), min=1e-9
        )

        # Domain adaptation
        adapted_embeddings = self.domain_adapter(pooled_embeddings)

        # Normalize embeddings
        normalized_embeddings = F.normalize(adapted_embeddings, p=2, dim=1)

        # Domain and concept type prediction
        domain_logits = self.domain_classifier(adapted_embeddings)
        concept_type_logits = self.concept_type_classifier(adapted_embeddings)

        return {
            'embeddings': normalized_embeddings,
            'domain_logits': domain_logits,
            'concept_type_logits': concept_type_logits,
            'raw_embeddings': adapted_embeddings
        }

    def encode_texts(self, texts: List[str]) -> torch.Tensor:
        """Encode a list of texts into embeddings."""
        # Tokenize
        encoded = self.tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=512,
            return_tensors='pt'
        )

        # Forward pass
        with torch.no_grad():
            outputs = self.forward(encoded['input_ids'], encoded['attention_mask'])

        return outputs['embeddings']


class EmbeddingEngine:
    """
    High-level embedding engine for semantic similarity and search.

    Provides APIs for:
    - Computing semantic similarity
    - Finding similar concepts
    - Cross-domain mapping
    - Concept clustering
    """

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        device: str = "cpu",
        cache_dir: Optional[str] = None
    ):
        self.device = device
        self.cache_dir = cache_dir

        # Load or create model
        if Path(f"{cache_dir}/api_embedding_model.pt").exists() if cache_dir else False:
            # Load fine-tuned model
            self.model = self._load_model(f"{cache_dir}/api_embedding_model.pt")
            logger.info("Loaded fine-tuned API embedding model")
        else:
            # Use sentence transformer as fallback
            self.model = SentenceTransformer(model_name, device=device)
            logger.info(f"Using pre-trained model: {model_name}")

        # Vector index for fast similarity search
        self.vector_index: Optional[faiss.Index] = None
        self.concept_vectors: List[ConceptVector] = []
        self.concept_lookup: Dict[str, int] = {}

    def encode_concepts(
        self,
        concepts: List[str],
        domains: Optional[List[str]] = None,
        concept_types: Optional[List[str]] = None,
        batch_size: int = 32
    ) -> np.ndarray:
        """
        Encode API concepts into semantic embeddings.

        Args:
            concepts: List of concept texts to encode
            domains: Optional domain information for each concept
            concept_types: Optional type information for each concept
            batch_size: Batch size for encoding

        Returns:
            Array of embeddings [num_concepts, embedding_dim]
        """
        # Process concepts in batches
        all_embeddings = []

        for i in range(0, len(concepts), batch_size):
            batch_concepts = concepts[i:i + batch_size]

            if hasattr(self.model, 'encode'):
                # Sentence transformer model
                batch_embeddings = self.model.encode(
                    batch_concepts,
                    convert_to_numpy=True,
                    normalize_embeddings=True
                )
            else:
                # Custom API embedding model
                batch_embeddings = self.model.encode_texts(batch_concepts)
                batch_embeddings = batch_embeddings.cpu().numpy()

            all_embeddings.append(batch_embeddings)

        return np.vstack(all_embeddings)

    def build_vector_index(
        self,
        concepts: List[ConceptVector],
        index_type: str = "flat"
    ) -> None:
        """
        Build FAISS index for fast similarity search.

        Args:
            concepts: List of concept vectors
            index_type: Type of FAISS index ('flat', 'ivf', 'hnsw')
        """
        self.concept_vectors = concepts
        self.concept_lookup = {concept.concept_id: i for i, concept in enumerate(concepts)}

        # Stack embeddings
        embeddings = np.vstack([concept.embedding for concept in concepts])
        embedding_dim = embeddings.shape[1]

        # Create FAISS index
        if index_type == "flat":
            self.vector_index = faiss.IndexFlatIP(embedding_dim)  # Inner product for normalized vectors
        elif index_type == "ivf":
            # Inverted file index for larger datasets
            nlist = min(100, len(concepts) // 4)
            quantizer = faiss.IndexFlatIP(embedding_dim)
            self.vector_index = faiss.IndexIVFFlat(quantizer, embedding_dim, nlist)
            self.vector_index.train(embeddings.astype(np.float32))
        elif index_type == "hnsw":
            # Hierarchical Navigable Small World for very fast search
            self.vector_index = faiss.IndexHNSWFlat(embedding_dim, 32)
            self.vector_index.hnsw.efConstruction = 200

        # Add vectors to index
        self.vector_index.add(embeddings.astype(np.float32))
        logger.info(f"Built {index_type} index with {len(concepts)} concepts")

    def find_similar_concepts(
        self,
        query_concept: str,
        top_k: int = 10,
        domain_filter: Optional[str] = None,
        similarity_threshold: float = 0.5
    ) -> List[SemanticMatch]:
        """
        Find concepts similar to the query concept.

        Args:
            query_concept: Text of the concept to find similarities for
            top_k: Number of top similar concepts to return
            domain_filter: Optional domain to filter results
            similarity_threshold: Minimum similarity score

        Returns:
            List of semantic matches sorted by similarity
        """
        if self.vector_index is None:
            logger.error("Vector index not built. Call build_vector_index first.")
            return []

        # Encode query concept
        query_embedding = self.encode_concepts([query_concept])[0]
        query_embedding = query_embedding.reshape(1, -1).astype(np.float32)

        # Search in index
        similarities, indices = self.vector_index.search(query_embedding, top_k * 2)  # Get more for filtering

        matches = []
        for similarity, idx in zip(similarities[0], indices[0]):
            if idx == -1:  # FAISS returns -1 for invalid indices
                continue

            concept = self.concept_vectors[idx]

            # Apply domain filter
            if domain_filter and concept.domain != domain_filter:
                continue

            # Apply similarity threshold
            if similarity < similarity_threshold:
                continue

            # Determine semantic type
            semantic_type = self._classify_semantic_type(similarity, concept, query_concept)

            match = SemanticMatch(
                source=query_concept,
                target=concept.text,
                similarity=float(similarity),
                embedding_distance=1.0 - float(similarity),
                semantic_type=semantic_type,
                confidence=min(float(similarity), 1.0)
            )
            matches.append(match)

            if len(matches) >= top_k:
                break

        return sorted(matches, key=lambda x: x.similarity, reverse=True)

    def compute_similarity_matrix(
        self,
        concepts1: List[str],
        concepts2: Optional[List[str]] = None
    ) -> np.ndarray:
        """
        Compute similarity matrix between two sets of concepts.

        Args:
            concepts1: First set of concepts
            concepts2: Second set of concepts (if None, compute self-similarity)

        Returns:
            Similarity matrix [len(concepts1), len(concepts2)]
        """
        embeddings1 = self.encode_concepts(concepts1)

        if concepts2 is None:
            embeddings2 = embeddings1
        else:
            embeddings2 = self.encode_concepts(concepts2)

        # Compute cosine similarity matrix
        similarity_matrix = cosine_similarity(embeddings1, embeddings2)
        return similarity_matrix

    def cross_domain_mapping(
        self,
        source_concepts: List[str],
        source_domain: str,
        target_domain: str,
        mapping_threshold: float = 0.6
    ) -> List[Tuple[str, str, float]]:
        """
        Find concept mappings between different API domains.

        Args:
            source_concepts: Concepts from source domain
            source_domain: Source domain name
            target_domain: Target domain name
            mapping_threshold: Minimum similarity for mapping

        Returns:
            List of (source_concept, target_concept, similarity) tuples
        """
        mappings = []

        # Get target domain concepts
        target_concepts = [
            concept for concept in self.concept_vectors
            if concept.domain == target_domain
        ]

        if not target_concepts:
            logger.warning(f"No concepts found for target domain: {target_domain}")
            return mappings

        for source_concept in source_concepts:
            similar_matches = self.find_similar_concepts(
                source_concept,
                top_k=5,
                domain_filter=target_domain,
                similarity_threshold=mapping_threshold
            )

            for match in similar_matches:
                mappings.append((source_concept, match.target, match.similarity))

        return sorted(mappings, key=lambda x: x[2], reverse=True)

    def _classify_semantic_type(
        self,
        similarity: float,
        target_concept: ConceptVector,
        query_concept: str
    ) -> str:
        """Classify the type of semantic relationship."""
        if similarity >= 0.95:
            return "exact"
        elif similarity >= 0.8:
            return "partial"
        elif similarity >= 0.6:
            return "conceptual"
        else:
            return "cross_domain"

    def _load_model(self, model_path: str) -> nn.Module:
        """Load a saved API embedding model."""
        # Placeholder for model loading logic
        pass

    def save_index(self, index_path: str) -> None:
        """Save the vector index and concept metadata."""
        if self.vector_index is None:
            logger.error("No index to save")
            return

        # Save FAISS index
        faiss.write_index(self.vector_index, f"{index_path}.index")

        # Save concept metadata
        with open(f"{index_path}.concepts", 'wb') as f:
            pickle.dump({
                'concept_vectors': self.concept_vectors,
                'concept_lookup': self.concept_lookup
            }, f)

        logger.info(f"Saved index to {index_path}")

    def load_index(self, index_path: str) -> None:
        """Load a saved vector index and concept metadata."""
        try:
            # Load FAISS index
            self.vector_index = faiss.read_index(f"{index_path}.index")

            # Load concept metadata
            with open(f"{index_path}.concepts", 'rb') as f:
                data = pickle.load(f)
                self.concept_vectors = data['concept_vectors']
                self.concept_lookup = data['concept_lookup']

            logger.info(f"Loaded index from {index_path}")
        except Exception as e:
            logger.error(f"Failed to load index: {e}")


class SemanticSimilarity:
    """
    High-level interface for semantic similarity operations.

    Provides simplified APIs for common semantic similarity tasks.
    """

    def __init__(self, embedding_engine: EmbeddingEngine):
        self.engine = embedding_engine

    def are_concepts_similar(
        self,
        concept1: str,
        concept2: str,
        threshold: float = 0.7
    ) -> Tuple[bool, float]:
        """
        Check if two concepts are semantically similar.

        Returns:
            (is_similar, similarity_score)
        """
        similarity_matrix = self.engine.compute_similarity_matrix([concept1], [concept2])
        similarity = similarity_matrix[0, 0]
        return similarity >= threshold, float(similarity)

    def find_concept_clusters(
        self,
        concepts: List[str],
        similarity_threshold: float = 0.8,
        min_cluster_size: int = 2
    ) -> List[List[str]]:
        """
        Group similar concepts into clusters.

        Args:
            concepts: List of concepts to cluster
            similarity_threshold: Minimum similarity for clustering
            min_cluster_size: Minimum concepts per cluster

        Returns:
            List of concept clusters
        """
        # Compute similarity matrix
        similarity_matrix = self.engine.compute_similarity_matrix(concepts)

        # Simple clustering based on similarity threshold
        clusters = []
        used_concepts = set()

        for i, concept in enumerate(concepts):
            if concept in used_concepts:
                continue

            # Find similar concepts
            similar_indices = np.where(similarity_matrix[i] >= similarity_threshold)[0]

            if len(similar_indices) >= min_cluster_size:
                cluster = [concepts[j] for j in similar_indices if concepts[j] not in used_concepts]
                if len(cluster) >= min_cluster_size:
                    clusters.append(cluster)
                    used_concepts.update(cluster)

        return clusters

    def suggest_concept_mappings(
        self,
        source_api_concepts: List[str],
        target_api_concepts: List[str],
        top_k_per_concept: int = 3
    ) -> Dict[str, List[Tuple[str, float]]]:
        """
        Suggest mappings between concepts from two different APIs.

        Returns:
            Dictionary mapping source concepts to list of (target_concept, similarity) tuples
        """
        mappings = {}

        # Build temporary index for target concepts
        target_vectors = []
        target_embeddings = self.engine.encode_concepts(target_api_concepts)

        for i, (concept, embedding) in enumerate(zip(target_api_concepts, target_embeddings)):
            target_vectors.append(ConceptVector(
                concept_id=f"target_{i}",
                text=concept,
                domain="target",
                concept_type="unknown",
                embedding=embedding
            ))

        # Temporarily build index
        original_vectors = self.engine.concept_vectors
        original_index = self.engine.vector_index

        self.engine.build_vector_index(target_vectors, index_type="flat")

        # Find mappings for each source concept
        for source_concept in source_api_concepts:
            similar_matches = self.engine.find_similar_concepts(
                source_concept,
                top_k=top_k_per_concept,
                similarity_threshold=0.3
            )

            mappings[source_concept] = [
                (match.target, match.similarity) for match in similar_matches
            ]

        # Restore original index
        self.engine.concept_vectors = original_vectors
        self.engine.vector_index = original_index

        return mappings


__all__ = [
    'EmbeddingEngine',
    'SemanticSimilarity',
    'APIEmbeddingModel',
    'SemanticMatch',
    'ConceptVector'
]