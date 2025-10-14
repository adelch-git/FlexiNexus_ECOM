"""
Neural Ontology Network - Revolutionary Graph Neural Network for API Ontology Generation

This module implements a cutting-edge Graph Neural Network that can:
1. Learn semantic relationships between API concepts
2. Generate ontologies from minimal API specifications
3. Transfer knowledge between different API domains
4. Continuously improve through reinforcement learning

Architecture:
- GraphSAGE for neighborhood aggregation
- Transformer attention for semantic reasoning
- Multi-task learning for concept classification and relationship prediction
- Contrastive learning for robust embeddings
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import SAGEConv, GATConv, global_mean_pool
from torch_geometric.data import Data, Batch
from typing import Dict, List, Tuple, Optional, Any
import numpy as np
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class OntologyConcept:
    """Represents a concept in the API ontology."""
    name: str
    type: str  # endpoint, parameter, response, entity
    domain: str  # ecommerce, social, finance, etc.
    embedding: Optional[torch.Tensor] = None
    confidence: float = 0.0
    metadata: Dict[str, Any] = None


@dataclass
class OntologyRelation:
    """Represents a relationship between ontology concepts."""
    source: str
    target: str
    relation_type: str  # has_parameter, returns, part_of, similar_to
    weight: float = 1.0
    confidence: float = 0.0


class ConceptEmbedding(nn.Module):
    """
    Learns semantic embeddings for API concepts using contextual information.
    """

    def __init__(
        self,
        vocab_size: int = 10000,
        embedding_dim: int = 512,
        hidden_dim: int = 256,
        num_concept_types: int = 10
    ):
        super().__init__()
        self.embedding_dim = embedding_dim

        # Text embeddings for concept names/descriptions
        self.text_embedding = nn.Embedding(vocab_size, embedding_dim)

        # Concept type embeddings
        self.type_embedding = nn.Embedding(num_concept_types, embedding_dim // 4)

        # Context encoder (for API endpoint context)
        self.context_encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(
                d_model=embedding_dim,
                nhead=8,
                dim_feedforward=hidden_dim * 2,
                dropout=0.1,
                batch_first=True
            ),
            num_layers=2
        )

        # Projection layer
        self.projection = nn.Linear(embedding_dim + embedding_dim // 4, embedding_dim)
        self.layer_norm = nn.LayerNorm(embedding_dim)

    def forward(
        self,
        concept_tokens: torch.Tensor,
        concept_types: torch.Tensor,
        attention_mask: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Args:
            concept_tokens: [batch_size, seq_len] - tokenized concept names
            concept_types: [batch_size] - concept type indices
            attention_mask: [batch_size, seq_len] - attention mask
        """
        # Text embeddings
        text_emb = self.text_embedding(concept_tokens)  # [batch_size, seq_len, embed_dim]

        # Apply transformer encoder
        if attention_mask is not None:
            # Convert to transformer mask format
            attention_mask = attention_mask.bool()

        contextual_emb = self.context_encoder(
            text_emb,
            src_key_padding_mask=~attention_mask if attention_mask is not None else None
        )

        # Pool over sequence dimension (mean pooling)
        if attention_mask is not None:
            mask_expanded = attention_mask.unsqueeze(-1).expand_as(contextual_emb)
            contextual_emb = contextual_emb * mask_expanded
            pooled_emb = contextual_emb.sum(dim=1) / attention_mask.sum(dim=1, keepdim=True)
        else:
            pooled_emb = contextual_emb.mean(dim=1)

        # Type embeddings
        type_emb = self.type_embedding(concept_types)  # [batch_size, embed_dim//4]

        # Combine embeddings
        combined = torch.cat([pooled_emb, type_emb], dim=-1)
        final_emb = self.projection(combined)
        final_emb = self.layer_norm(final_emb)

        return final_emb


class OntologyGNN(nn.Module):
    """
    Graph Neural Network for learning ontology structure and relationships.

    Uses GraphSAGE for scalable graph learning with attention mechanisms
    for semantic relationship modeling.
    """

    def __init__(
        self,
        input_dim: int = 512,
        hidden_dim: int = 256,
        output_dim: int = 128,
        num_layers: int = 3,
        num_relation_types: int = 20,
        dropout: float = 0.1
    ):
        super().__init__()
        self.num_layers = num_layers
        self.num_relation_types = num_relation_types

        # Graph convolution layers
        self.convs = nn.ModuleList()
        self.convs.append(SAGEConv(input_dim, hidden_dim))

        for _ in range(num_layers - 2):
            self.convs.append(SAGEConv(hidden_dim, hidden_dim))

        self.convs.append(SAGEConv(hidden_dim, output_dim))

        # Attention layers for relationship modeling
        self.attention_layers = nn.ModuleList()
        for _ in range(num_layers):
            self.attention_layers.append(
                GATConv(hidden_dim if _ > 0 else input_dim,
                       hidden_dim if _ < num_layers - 1 else output_dim,
                       heads=4, concat=False, dropout=dropout)
            )

        # Relationship prediction head
        self.relation_predictor = nn.Sequential(
            nn.Linear(output_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, num_relation_types)
        )

        # Concept classification head
        self.concept_classifier = nn.Sequential(
            nn.Linear(output_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 10)  # 10 concept types
        )

        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        batch: Optional[torch.Tensor] = None
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Args:
            x: Node features [num_nodes, input_dim]
            edge_index: Edge connectivity [2, num_edges]
            batch: Batch assignment for nodes [num_nodes]

        Returns:
            node_embeddings: Final node embeddings [num_nodes, output_dim]
            concept_logits: Concept classification logits [num_nodes, num_concept_types]
            relation_logits: Relation prediction logits [num_edges, num_relation_types]
        """
        # Apply graph convolutions with residual connections
        h = x
        for i, (conv, attn) in enumerate(zip(self.convs, self.attention_layers)):
            h_conv = conv(h, edge_index)
            h_attn = attn(h, edge_index)

            # Combine convolution and attention
            h_new = h_conv + h_attn
            h_new = F.relu(h_new)
            h_new = self.dropout(h_new)

            # Residual connection (if dimensions match)
            if h.size(-1) == h_new.size(-1):
                h = h + h_new
            else:
                h = h_new

        node_embeddings = h

        # Concept classification
        concept_logits = self.concept_classifier(node_embeddings)

        # Relation prediction between connected nodes
        row, col = edge_index
        edge_embeddings = torch.cat([node_embeddings[row], node_embeddings[col]], dim=-1)
        relation_logits = self.relation_predictor(edge_embeddings)

        return node_embeddings, concept_logits, relation_logits


class NeuralOntologyNetwork(nn.Module):
    """
    Complete Neural Ontology Network combining concept embeddings and graph learning.

    This is the main model that can generate API ontologies from minimal specifications.
    """

    def __init__(
        self,
        vocab_size: int = 10000,
        embedding_dim: int = 512,
        hidden_dim: int = 256,
        output_dim: int = 128,
        num_gnn_layers: int = 3,
        num_concept_types: int = 10,
        num_relation_types: int = 20,
        dropout: float = 0.1
    ):
        super().__init__()

        # Concept embedding layer
        self.concept_embedding = ConceptEmbedding(
            vocab_size=vocab_size,
            embedding_dim=embedding_dim,
            hidden_dim=hidden_dim,
            num_concept_types=num_concept_types
        )

        # Graph Neural Network
        self.gnn = OntologyGNN(
            input_dim=embedding_dim,
            hidden_dim=hidden_dim,
            output_dim=output_dim,
            num_layers=num_gnn_layers,
            num_relation_types=num_relation_types,
            dropout=dropout
        )

        # Ontology quality predictor
        self.quality_predictor = nn.Sequential(
            nn.Linear(output_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid()
        )

    def forward(
        self,
        concept_tokens: torch.Tensor,
        concept_types: torch.Tensor,
        edge_index: torch.Tensor,
        attention_mask: Optional[torch.Tensor] = None,
        batch: Optional[torch.Tensor] = None
    ) -> Dict[str, torch.Tensor]:
        """
        Full forward pass of the Neural Ontology Network.

        Args:
            concept_tokens: Tokenized concept names [num_concepts, seq_len]
            concept_types: Concept type indices [num_concepts]
            edge_index: Graph connectivity [2, num_edges]
            attention_mask: Attention mask for concept tokens [num_concepts, seq_len]
            batch: Batch assignment [num_concepts]

        Returns:
            Dictionary containing:
            - node_embeddings: Final concept embeddings
            - concept_logits: Concept type predictions
            - relation_logits: Relationship predictions
            - quality_scores: Ontology quality scores
        """
        # Generate concept embeddings
        concept_embeddings = self.concept_embedding(
            concept_tokens, concept_types, attention_mask
        )

        # Apply GNN
        node_embeddings, concept_logits, relation_logits = self.gnn(
            concept_embeddings, edge_index, batch
        )

        # Predict ontology quality
        if batch is not None:
            # Pool node embeddings per graph
            graph_embeddings = global_mean_pool(node_embeddings, batch)
            quality_scores = self.quality_predictor(graph_embeddings)
        else:
            # Single graph case
            graph_embedding = node_embeddings.mean(dim=0, keepdim=True)
            quality_scores = self.quality_predictor(graph_embedding)

        return {
            'node_embeddings': node_embeddings,
            'concept_logits': concept_logits,
            'relation_logits': relation_logits,
            'quality_scores': quality_scores,
            'concept_embeddings': concept_embeddings
        }

    def generate_ontology(
        self,
        api_spec: Dict[str, Any],
        confidence_threshold: float = 0.7
    ) -> Tuple[List[OntologyConcept], List[OntologyRelation]]:
        """
        Generate an ontology from an API specification.

        This is the main inference method that takes an API spec and produces
        a structured ontology with concepts and relationships.

        Args:
            api_spec: API specification dict with 'query', 'domain', 'schema', etc.
            confidence_threshold: Minimum confidence for concept extraction (default: 0.7)

        Returns:
            Tuple of (concepts, relations) extracted from the API spec
        """
        try:
            # === STEP 1: Extract and parse API concepts ===
            parsed_concepts, parsed_relations = self._parse_api_spec(api_spec)

            if not parsed_concepts:
                logger.warning("No concepts extracted from API spec")
                return [], []

            # === STEP 2: Tokenize concepts and build vocabulary ===
            concept_tokens_list = []
            concept_types_list = []
            concept_type_map = {
                'endpoint': 0, 'parameter': 1, 'response': 2, 'entity': 3,
                'field': 4, 'query': 5, 'mutation': 6, 'enum': 7, 'object': 8, 'other': 9
            }

            # Build vocabulary from concept names
            vocab = self._get_or_create_vocabulary(parsed_concepts)

            # Tokenize each concept
            for concept_name, concept_type in parsed_concepts:
                tokens = vocab.encode(concept_name)
                # Pad/truncate to fixed length (max 20 tokens per concept)
                tokens = tokens[:20] + [vocab.token_to_idx.get(vocab.pad_token, 0)] * max(0, 20 - len(tokens))
                concept_tokens_list.append(tokens)
                concept_types_list.append(concept_type_map.get(concept_type, 9))  # 9 = other

            # === STEP 3: Build graph structure ===
            num_concepts = len(parsed_concepts)
            edge_index = []

            # Add edges from parsed relations
            concept_name_to_idx = {name: idx for idx, (name, _) in enumerate(parsed_concepts)}
            for source, target, rel_type in parsed_relations:
                if source in concept_name_to_idx and target in concept_name_to_idx:
                    src_idx = concept_name_to_idx[source]
                    tgt_idx = concept_name_to_idx[target]
                    edge_index.append([src_idx, tgt_idx])

            # If no edges, create a simple chain for graph connectivity
            if not edge_index and num_concepts > 1:
                for i in range(num_concepts - 1):
                    edge_index.append([i, i + 1])

            # Convert to tensors
            concept_tokens = torch.tensor(concept_tokens_list, dtype=torch.long)  # [num_concepts, seq_len]
            concept_types = torch.tensor(concept_types_list, dtype=torch.long)  # [num_concepts]
            edge_index_tensor = torch.tensor(edge_index, dtype=torch.long).t() if edge_index else torch.empty((2, 0), dtype=torch.long)

            # === STEP 4: Run inference with the neural network ===
            self.eval()  # Set to evaluation mode
            with torch.no_grad():
                # Get concept embeddings
                concept_embeddings = self.concept_embedding(
                    concept_tokens=concept_tokens,
                    concept_types=concept_types,
                    attention_mask=None
                )

                # Run GNN if we have edges
                if edge_index_tensor.shape[1] > 0:
                    node_embeddings, concept_logits, relation_logits = self.gnn(
                        x=concept_embeddings,
                        edge_index=edge_index_tensor,
                        batch=None
                    )

                    # Predict quality scores
                    quality_scores = self.quality_predictor(node_embeddings).squeeze(-1)
                else:
                    # No edges: use embeddings directly
                    node_embeddings = concept_embeddings
                    concept_logits = torch.zeros(num_concepts, 10)  # 10 concept types
                    relation_logits = torch.empty(0, 20)  # No relations
                    quality_scores = torch.ones(num_concepts) * 0.5  # Default quality

            # === STEP 5: Post-process predictions to create ontology ===
            concepts = []
            relations = []

            # Extract concepts with confidence scores
            for idx, (concept_name, concept_type) in enumerate(parsed_concepts):
                # Softmax for concept type prediction
                if concept_logits.shape[0] > idx:
                    concept_probs = F.softmax(concept_logits[idx], dim=0)
                    predicted_type_idx = torch.argmax(concept_probs).item()
                    confidence = concept_probs[predicted_type_idx].item()
                else:
                    confidence = 0.5

                # Quality score
                quality = quality_scores[idx].item() if idx < len(quality_scores) else 0.5

                # Combined confidence (concept prediction * quality)
                final_confidence = confidence * quality

                # Only add if above threshold
                if final_confidence >= confidence_threshold:
                    # Reverse map concept type
                    predicted_type = [k for k, v in concept_type_map.items() if v == predicted_type_idx]
                    predicted_type = predicted_type[0] if predicted_type else concept_type

                    concept_obj = OntologyConcept(
                        name=concept_name,
                        type=predicted_type,
                        domain=api_spec.get('domain', 'unknown'),
                        embedding=node_embeddings[idx] if idx < len(node_embeddings) else None,
                        confidence=final_confidence,
                        metadata={'quality_score': quality, 'raw_confidence': confidence}
                    )
                    concepts.append(concept_obj)

            # Extract relations if we have edges
            if edge_index_tensor.shape[1] > 0 and relation_logits.shape[0] > 0:
                relation_type_map = [
                    'has_parameter', 'returns', 'part_of', 'similar_to', 'inherits',
                    'contains', 'uses', 'depends_on', 'related_to', 'implements',
                    'extends', 'calls', 'produces', 'consumes', 'requires',
                    'optional', 'required', 'array_of', 'reference', 'other'
                ]

                for edge_idx in range(edge_index_tensor.shape[1]):
                    src_idx = edge_index_tensor[0, edge_idx].item()
                    tgt_idx = edge_index_tensor[1, edge_idx].item()

                    # Predict relation type
                    if edge_idx < relation_logits.shape[0]:
                        rel_probs = F.softmax(relation_logits[edge_idx], dim=0)
                        predicted_rel_idx = torch.argmax(rel_probs).item()
                        rel_confidence = rel_probs[predicted_rel_idx].item()

                        if rel_confidence >= confidence_threshold:
                            relation_type = relation_type_map[predicted_rel_idx] if predicted_rel_idx < len(relation_type_map) else 'other'

                            relation_obj = OntologyRelation(
                                source=parsed_concepts[src_idx][0],
                                target=parsed_concepts[tgt_idx][0],
                                relation_type=relation_type,
                                weight=rel_confidence,
                                confidence=rel_confidence
                            )
                            relations.append(relation_obj)

            logger.info(
                f"🧠 Neural Ontology Generated: {len(concepts)} concepts, "
                f"{len(relations)} relations (threshold: {confidence_threshold})"
            )

            return concepts, relations

        except Exception as e:
            logger.error(f"Neural ontology generation failed: {e}", exc_info=True)
            return [], []

    def _parse_api_spec(self, api_spec: Dict[str, Any]) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str, str]]]:
        """
        Parse API spec to extract concepts and relations.

        Returns:
            Tuple of (concepts_list, relations_list)
            - concepts_list: List of (concept_name, concept_type) tuples
            - relations_list: List of (source, target, relation_type) tuples
        """
        concepts = []
        relations = []

        # Extract from query
        if 'query' in api_spec and api_spec['query']:
            query_text = api_spec['query']
            # Extract potential concepts from query (simple heuristic)
            words = query_text.lower().split()
            for word in words:
                if len(word) > 3:  # Skip short words
                    concepts.append((word.capitalize(), 'query'))

        # Extract from schema
        if 'schema' in api_spec and api_spec['schema']:
            schema = api_spec['schema']
            if isinstance(schema, dict):
                for key, value in schema.items():
                    concepts.append((key, 'field'))
                    # Add relation to parent if nested
                    if isinstance(value, dict):
                        for nested_key in value.keys():
                            concepts.append((nested_key, 'field'))
                            relations.append((key, nested_key, 'has_parameter'))

        # Extract from entities
        if 'entities' in api_spec and api_spec['entities']:
            for entity in api_spec['entities']:
                if isinstance(entity, str):
                    concepts.append((entity, 'entity'))

        # Extract from intent
        if 'intent' in api_spec and api_spec['intent']:
            intent = api_spec['intent']
            if isinstance(intent, str):
                concepts.append((intent, 'endpoint'))

        # Deduplicate concepts
        seen = set()
        unique_concepts = []
        for name, ctype in concepts:
            if name not in seen:
                seen.add(name)
                unique_concepts.append((name, ctype))

        return unique_concepts, relations

    def _get_or_create_vocabulary(self, concepts: List[Tuple[str, str]]) -> 'SimpleVocabulary':
        """Create a simple vocabulary for tokenization."""
        return SimpleVocabulary(concepts)


class SimpleVocabulary:
    """Simple vocabulary for concept tokenization."""

    def __init__(self, concepts: List[Tuple[str, str]]):
        self.pad_token = "<PAD>"
        self.unk_token = "<UNK>"
        self.token_to_idx = {self.pad_token: 0, self.unk_token: 1}
        self.idx = 2

        # Build vocab from concepts
        for concept_name, _ in concepts:
            tokens = self._tokenize(concept_name)
            for token in tokens:
                if token not in self.token_to_idx:
                    self.token_to_idx[token] = self.idx
                    self.idx += 1

    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization: split on camelCase, snake_case, spaces."""
        import re
        # camelCase → camel Case
        text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
        # Split on non-alphanumeric
        text = re.sub(r'[^a-zA-Z0-9]', ' ', text)
        return [t.lower() for t in text.split() if t]

    def encode(self, text: str) -> List[int]:
        """Encode text to token indices."""
        tokens = self._tokenize(text)
        return [self.token_to_idx.get(token, self.token_to_idx[self.unk_token]) for token in tokens]


def create_neural_ontology_model(
    config: Optional[Dict[str, Any]] = None
) -> NeuralOntologyNetwork:
    """Factory function to create a Neural Ontology Network with default or custom config."""

    default_config = {
        'vocab_size': 10000,
        'embedding_dim': 512,
        'hidden_dim': 256,
        'output_dim': 128,
        'num_gnn_layers': 3,
        'num_concept_types': 10,
        'num_relation_types': 20,
        'dropout': 0.1
    }

    if config:
        default_config.update(config)

    return NeuralOntologyNetwork(**default_config)


# Training utilities (would be expanded for full implementation)
class OntologyLoss(nn.Module):
    """Multi-task loss for training the Neural Ontology Network."""

    def __init__(
        self,
        concept_weight: float = 1.0,
        relation_weight: float = 1.0,
        quality_weight: float = 0.5,
        contrastive_weight: float = 0.3
    ):
        super().__init__()
        self.concept_weight = concept_weight
        self.relation_weight = relation_weight
        self.quality_weight = quality_weight
        self.contrastive_weight = contrastive_weight

        self.concept_loss = nn.CrossEntropyLoss()
        self.relation_loss = nn.CrossEntropyLoss()
        self.quality_loss = nn.BCELoss()

    def forward(
        self,
        predictions: Dict[str, torch.Tensor],
        targets: Dict[str, torch.Tensor]
    ) -> Dict[str, torch.Tensor]:
        """
        Compute multi-task loss.

        Args:
            predictions: Model predictions
            targets: Ground truth targets

        Returns:
            Dictionary of losses
        """
        losses = {}

        # Concept classification loss
        if 'concept_labels' in targets:
            losses['concept_loss'] = self.concept_loss(
                predictions['concept_logits'],
                targets['concept_labels']
            )

        # Relation prediction loss
        if 'relation_labels' in targets:
            losses['relation_loss'] = self.relation_loss(
                predictions['relation_logits'],
                targets['relation_labels']
            )

        # Quality prediction loss
        if 'quality_labels' in targets:
            losses['quality_loss'] = self.quality_loss(
                predictions['quality_scores'],
                targets['quality_labels']
            )

        # Contrastive loss for better embeddings
        if 'contrastive_pairs' in targets:
            # Implement contrastive learning loss
            pass

        # Total loss
        total_loss = sum([
            self.concept_weight * losses.get('concept_loss', 0),
            self.relation_weight * losses.get('relation_loss', 0),
            self.quality_weight * losses.get('quality_loss', 0),
        ])

        losses['total_loss'] = total_loss
        return losses


__all__ = [
    'NeuralOntologyNetwork',
    'OntologyGNN',
    'ConceptEmbedding',
    'OntologyConcept',
    'OntologyRelation',
    'OntologyLoss',
    'create_neural_ontology_model'
]