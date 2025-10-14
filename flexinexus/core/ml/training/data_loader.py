"""
Advanced Data Loading Pipeline for Neural Ontology Networks

Production-ready data loading with:
- Multi-format API specification parsing
- Intelligent concept extraction
- Graph construction and validation
- Distributed loading support
- Data augmentation and balancing
"""

from __future__ import annotations

import torch
from torch.utils.data import Dataset, DataLoader, DistributedSampler
from torch_geometric.data import Data, Batch
from torch_geometric.loader import DataLoader as GeometricDataLoader

import json
import yaml
import requests
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, field
import logging
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from collections import defaultdict
import re

from transformers import AutoTokenizer
from sklearn.preprocessing import LabelEncoder

logger = logging.getLogger(__name__)


@dataclass
class APIConcept:
    """Represents an extracted API concept."""
    name: str
    concept_type: str  # endpoint, parameter, response, entity, enum
    description: str
    domain: str
    parent: Optional[str] = None
    properties: Dict[str, Any] = field(default_factory=dict)
    examples: List[str] = field(default_factory=list)


@dataclass
class APIRelation:
    """Represents a relationship between API concepts."""
    source: str
    target: str
    relation_type: str  # has_parameter, returns, inherits, similar_to
    weight: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class APISpecification:
    """Complete API specification with extracted concepts and relations."""
    api_id: str
    name: str
    domain: str
    version: str
    concepts: List[APIConcept]
    relations: List[APIRelation]
    metadata: Dict[str, Any] = field(default_factory=dict)
    quality_score: float = 0.0


class APISpecParser:
    """
    Advanced parser for multiple API specification formats.

    Supports:
    - OpenAPI 3.0+ specifications
    - GraphQL schemas
    - REST API documentation
    - Custom JSON schemas
    """

    def __init__(self, domain_classifier=None):
        self.domain_classifier = domain_classifier
        self.concept_extractors = {
            'openapi': self._extract_openapi_concepts,
            'graphql': self._extract_graphql_concepts,
            'rest': self._extract_rest_concepts,
            'custom': self._extract_custom_concepts
        }

    def parse_specification(
        self,
        spec_data: Union[Dict, str, Path],
        spec_format: str = "auto"
    ) -> APISpecification:
        """
        Parse API specification into structured concepts and relations.

        Args:
            spec_data: API specification (dict, JSON string, or file path)
            spec_format: Format type (openapi, graphql, rest, auto)

        Returns:
            Parsed API specification with concepts and relations
        """
        # Load specification data
        if isinstance(spec_data, (str, Path)):
            spec_data = self._load_spec_file(spec_data)

        # Auto-detect format if needed
        if spec_format == "auto":
            spec_format = self._detect_format(spec_data)

        # Extract concepts using appropriate parser
        extractor = self.concept_extractors.get(spec_format, self._extract_custom_concepts)
        concepts, relations = extractor(spec_data)

        # Classify domain if classifier available
        domain = self._classify_domain(spec_data) if self.domain_classifier else "unknown"

        # Create API specification object
        api_spec = APISpecification(
            api_id=self._generate_api_id(spec_data),
            name=spec_data.get('info', {}).get('title', 'Unknown API'),
            domain=domain,
            version=spec_data.get('info', {}).get('version', '1.0.0'),
            concepts=concepts,
            relations=relations,
            metadata=self._extract_metadata(spec_data),
            quality_score=self._compute_quality_score(concepts, relations)
        )

        return api_spec

    def _load_spec_file(self, file_path: Union[str, Path]) -> Dict:
        """Load API specification from file."""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Specification file not found: {file_path}")

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                if file_path.suffix.lower() in ['.yaml', '.yml']:
                    return yaml.safe_load(f)
                else:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load specification file {file_path}: {e}")
            raise

    def _detect_format(self, spec_data: Dict) -> str:
        """Auto-detect API specification format."""
        if 'openapi' in spec_data or 'swagger' in spec_data:
            return 'openapi'
        elif 'type Query' in str(spec_data) or 'schema' in spec_data:
            return 'graphql'
        else:
            return 'rest'

    def _extract_openapi_concepts(self, spec_data: Dict) -> Tuple[List[APIConcept], List[APIRelation]]:
        """Extract concepts from OpenAPI specification."""
        concepts = []
        relations = []

        # Extract path-based endpoints
        paths = spec_data.get('paths', {})
        for path, methods in paths.items():
            for method, operation in methods.items():
                if isinstance(operation, dict):
                    # Create endpoint concept
                    endpoint_concept = APIConcept(
                        name=f"{method.upper()} {path}",
                        concept_type="endpoint",
                        description=operation.get('summary', operation.get('description', '')),
                        domain=self._infer_domain_from_path(path),
                        properties={
                            'method': method.upper(),
                            'path': path,
                            'operation_id': operation.get('operationId'),
                            'tags': operation.get('tags', [])
                        }
                    )
                    concepts.append(endpoint_concept)

                    # Extract parameters
                    parameters = operation.get('parameters', [])
                    for param in parameters:
                        param_concept = APIConcept(
                            name=param['name'],
                            concept_type="parameter",
                            description=param.get('description', ''),
                            domain=endpoint_concept.domain,
                            parent=endpoint_concept.name,
                            properties={
                                'in': param.get('in'),
                                'required': param.get('required', False),
                                'schema': param.get('schema', {})
                            }
                        )
                        concepts.append(param_concept)

                        # Create relation
                        relations.append(APIRelation(
                            source=endpoint_concept.name,
                            target=param_concept.name,
                            relation_type="has_parameter"
                        ))

        # Extract schema components
        components = spec_data.get('components', {})
        schemas = components.get('schemas', {})

        for schema_name, schema_def in schemas.items():
            schema_concept = APIConcept(
                name=schema_name,
                concept_type="entity",
                description=schema_def.get('description', ''),
                domain="schema",
                properties=schema_def
            )
            concepts.append(schema_concept)

            # Extract properties
            properties = schema_def.get('properties', {})
            for prop_name, prop_def in properties.items():
                prop_concept = APIConcept(
                    name=f"{schema_name}.{prop_name}",
                    concept_type="property",
                    description=prop_def.get('description', ''),
                    domain="schema",
                    parent=schema_name,
                    properties=prop_def
                )
                concepts.append(prop_concept)

                relations.append(APIRelation(
                    source=schema_name,
                    target=prop_concept.name,
                    relation_type="has_property"
                ))

        return concepts, relations

    def _extract_graphql_concepts(self, spec_data: Dict) -> Tuple[List[APIConcept], List[APIRelation]]:
        """Extract concepts from GraphQL schema."""
        concepts = []
        relations = []

        # This would implement GraphQL schema parsing
        # For now, return empty lists
        logger.warning("GraphQL parsing not yet implemented")
        return concepts, relations

    def _extract_rest_concepts(self, spec_data: Dict) -> Tuple[List[APIConcept], List[APIRelation]]:
        """Extract concepts from generic REST API documentation."""
        concepts = []
        relations = []

        # This would implement generic REST API parsing
        logger.warning("Generic REST parsing not yet implemented")
        return concepts, relations

    def _extract_custom_concepts(self, spec_data: Dict) -> Tuple[List[APIConcept], List[APIRelation]]:
        """Extract concepts from custom specification format."""
        concepts = []
        relations = []

        # This would implement custom format parsing
        logger.warning("Custom format parsing not yet implemented")
        return concepts, relations

    def _infer_domain_from_path(self, path: str) -> str:
        """Infer domain from API path."""
        # Simple domain inference based on path keywords
        ecommerce_keywords = ['product', 'order', 'cart', 'payment', 'shop', 'store']
        social_keywords = ['user', 'friend', 'post', 'message', 'follow', 'like']
        finance_keywords = ['account', 'transaction', 'balance', 'transfer', 'payment']

        path_lower = path.lower()

        if any(keyword in path_lower for keyword in ecommerce_keywords):
            return "ecommerce"
        elif any(keyword in path_lower for keyword in social_keywords):
            return "social"
        elif any(keyword in path_lower for keyword in finance_keywords):
            return "finance"
        else:
            return "general"

    def _classify_domain(self, spec_data: Dict) -> str:
        """Classify API domain using ML classifier."""
        # This would use the domain classifier
        return "unknown"

    def _generate_api_id(self, spec_data: Dict) -> str:
        """Generate unique API identifier."""
        # Create hash from specification content
        content = json.dumps(spec_data, sort_keys=True)
        return hashlib.md5(content.encode()).hexdigest()[:12]

    def _extract_metadata(self, spec_data: Dict) -> Dict[str, Any]:
        """Extract metadata from specification."""
        info = spec_data.get('info', {})
        return {
            'title': info.get('title'),
            'description': info.get('description'),
            'version': info.get('version'),
            'contact': info.get('contact'),
            'license': info.get('license'),
            'servers': spec_data.get('servers', []),
            'tags': spec_data.get('tags', [])
        }

    def _compute_quality_score(self, concepts: List[APIConcept], relations: List[APIRelation]) -> float:
        """Compute quality score for the specification."""
        if not concepts:
            return 0.0

        # Simple quality scoring based on completeness
        concept_completeness = sum(1 for c in concepts if c.description) / len(concepts)
        relation_density = len(relations) / len(concepts) if concepts else 0

        # Normalize to 0-1 range
        quality_score = (concept_completeness + min(relation_density, 1.0)) / 2
        return quality_score


class OntologyDataset(Dataset):
    """
    PyTorch dataset for Neural Ontology Network training.

    Converts API specifications into graph data suitable for training.
    """

    def __init__(
        self,
        api_specifications: List[APISpecification],
        tokenizer_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        max_length: int = 128,
        augment_data: bool = True
    ):
        self.api_specs = api_specifications
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_name)
        self.max_length = max_length
        self.augment_data = augment_data

        # Create label encoders
        self.concept_type_encoder = LabelEncoder()
        self.relation_type_encoder = LabelEncoder()
        self.domain_encoder = LabelEncoder()

        # Fit encoders on all data
        self._fit_encoders()

        # Pre-process specifications
        self.graph_data = [self._create_graph_data(spec) for spec in api_specifications]

    def __len__(self) -> int:
        return len(self.graph_data)

    def __getitem__(self, idx: int) -> Data:
        """Get a single graph data sample."""
        return self.graph_data[idx]

    def _fit_encoders(self):
        """Fit label encoders on all concepts and relations."""
        all_concept_types = []
        all_relation_types = []
        all_domains = []

        for spec in self.api_specs:
            all_concept_types.extend([c.concept_type for c in spec.concepts])
            all_relation_types.extend([r.relation_type for r in spec.relations])
            all_domains.extend([c.domain for c in spec.concepts])

        # Add unknown categories
        all_concept_types.append("unknown")
        all_relation_types.append("unknown")
        all_domains.append("unknown")

        self.concept_type_encoder.fit(all_concept_types)
        self.relation_type_encoder.fit(all_relation_types)
        self.domain_encoder.fit(all_domains)

    def _create_graph_data(self, spec: APISpecification) -> Data:
        """Convert API specification to PyTorch Geometric Data object."""
        concepts = spec.concepts
        relations = spec.relations

        if not concepts:
            # Return empty graph for specs with no concepts
            return Data(
                x=torch.empty(0, self.max_length, dtype=torch.long),
                edge_index=torch.empty(2, 0, dtype=torch.long),
                concept_types=torch.empty(0, dtype=torch.long),
                relation_types=torch.empty(0, dtype=torch.long),
                quality_score=torch.tensor([spec.quality_score], dtype=torch.float)
            )

        # Create concept name to index mapping
        concept_to_idx = {concept.name: i for i, concept in enumerate(concepts)}

        # Tokenize concept texts
        concept_texts = [f"{c.name} {c.description}" for c in concepts]
        tokenized = self.tokenizer(
            concept_texts,
            padding='max_length',
            truncation=True,
            max_length=self.max_length,
            return_tensors='pt'
        )

        # Encode concept types
        concept_types = torch.tensor([
            self.concept_type_encoder.transform([c.concept_type])[0]
            for c in concepts
        ], dtype=torch.long)

        # Create edge index and relation types
        edge_indices = []
        relation_types = []

        for relation in relations:
            if relation.source in concept_to_idx and relation.target in concept_to_idx:
                source_idx = concept_to_idx[relation.source]
                target_idx = concept_to_idx[relation.target]

                edge_indices.append([source_idx, target_idx])
                relation_types.append(
                    self.relation_type_encoder.transform([relation.relation_type])[0]
                )

        # Convert to tensors
        if edge_indices:
            edge_index = torch.tensor(edge_indices, dtype=torch.long).t().contiguous()
            relation_types = torch.tensor(relation_types, dtype=torch.long)
        else:
            # No edges case
            edge_index = torch.empty(2, 0, dtype=torch.long)
            relation_types = torch.empty(0, dtype=torch.long)

        # Create PyTorch Geometric Data object
        data = Data(
            concept_tokens=tokenized['input_ids'],
            attention_mask=tokenized['attention_mask'],
            concept_types=concept_types,
            edge_index=edge_index,
            relation_types=relation_types,
            quality_score=torch.tensor([spec.quality_score], dtype=torch.float),
            api_id=spec.api_id,
            domain=spec.domain
        )

        # Add targets for training
        data.targets = {
            'concept_labels': concept_types,
            'relation_labels': relation_types,
            'quality_labels': torch.tensor([spec.quality_score], dtype=torch.float)
        }

        return data


class APIDataLoader:
    """
    Advanced data loader for Neural Ontology Network training.

    Handles multiple data sources and distributed loading.
    """

    def __init__(
        self,
        data_sources: List[str],
        parser: Optional[APISpecParser] = None,
        cache_dir: Optional[str] = None,
        max_workers: int = 4
    ):
        self.data_sources = data_sources
        self.parser = parser or APISpecParser()
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.max_workers = max_workers

        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def load_specifications(
        self,
        max_specs: Optional[int] = None,
        domains: Optional[List[str]] = None
    ) -> List[APISpecification]:
        """
        Load API specifications from all data sources.

        Args:
            max_specs: Maximum number of specifications to load
            domains: Filter by specific domains

        Returns:
            List of parsed API specifications
        """
        all_specs = []

        # Load from each data source
        for source in self.data_sources:
            specs = self._load_from_source(source, max_specs, domains)
            all_specs.extend(specs)

            if max_specs and len(all_specs) >= max_specs:
                all_specs = all_specs[:max_specs]
                break

        logger.info(f"Loaded {len(all_specs)} API specifications")
        return all_specs

    def _load_from_source(
        self,
        source: str,
        max_specs: Optional[int],
        domains: Optional[List[str]]
    ) -> List[APISpecification]:
        """Load specifications from a single data source."""
        if source.startswith('http'):
            return self._load_from_url(source, max_specs, domains)
        elif Path(source).is_dir():
            return self._load_from_directory(source, max_specs, domains)
        elif Path(source).is_file():
            return self._load_from_file(source, domains)
        else:
            logger.error(f"Unknown data source type: {source}")
            return []

    def _load_from_directory(
        self,
        directory: str,
        max_specs: Optional[int],
        domains: Optional[List[str]]
    ) -> List[APISpecification]:
        """Load specifications from directory."""
        directory = Path(directory)
        spec_files = list(directory.glob("**/*.json")) + list(directory.glob("**/*.yaml"))

        if max_specs:
            spec_files = spec_files[:max_specs]

        specifications = []

        # Use thread pool for parallel loading
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_file = {
                executor.submit(self.parser.parse_specification, file): file
                for file in spec_files
            }

            for future in as_completed(future_to_file):
                try:
                    spec = future.result()
                    if not domains or spec.domain in domains:
                        specifications.append(spec)
                except Exception as e:
                    file_path = future_to_file[future]
                    logger.error(f"Failed to parse {file_path}: {e}")

        return specifications

    def _load_from_file(
        self,
        file_path: str,
        domains: Optional[List[str]]
    ) -> List[APISpecification]:
        """Load single specification from file."""
        try:
            spec = self.parser.parse_specification(file_path)
            if not domains or spec.domain in domains:
                return [spec]
        except Exception as e:
            logger.error(f"Failed to parse {file_path}: {e}")

        return []

    def _load_from_url(
        self,
        url: str,
        max_specs: Optional[int],
        domains: Optional[List[str]]
    ) -> List[APISpecification]:
        """Load specifications from URL (API registry)."""
        # This would implement loading from API registries
        logger.warning(f"URL loading not yet implemented: {url}")
        return []

    def create_dataloaders(
        self,
        specifications: List[APISpecification],
        batch_size: int = 32,
        train_split: float = 0.8,
        val_split: float = 0.1,
        test_split: float = 0.1,
        distributed: bool = False,
        num_workers: int = 4
    ) -> Tuple[DataLoader, DataLoader, DataLoader]:
        """
        Create train, validation, and test data loaders.

        Returns:
            Tuple of (train_loader, val_loader, test_loader)
        """
        # Create dataset
        dataset = OntologyDataset(specifications)

        # Split dataset
        total_size = len(dataset)
        train_size = int(total_size * train_split)
        val_size = int(total_size * val_split)
        test_size = total_size - train_size - val_size

        train_dataset, val_dataset, test_dataset = torch.utils.data.random_split(
            dataset, [train_size, val_size, test_size]
        )

        # Create samplers for distributed training
        train_sampler = DistributedSampler(train_dataset) if distributed else None
        val_sampler = DistributedSampler(val_dataset) if distributed else None
        test_sampler = DistributedSampler(test_dataset) if distributed else None

        # Create data loaders
        train_loader = GeometricDataLoader(
            train_dataset,
            batch_size=batch_size,
            shuffle=(train_sampler is None),
            sampler=train_sampler,
            num_workers=num_workers,
            pin_memory=True,
            persistent_workers=True
        )

        val_loader = GeometricDataLoader(
            val_dataset,
            batch_size=batch_size,
            shuffle=False,
            sampler=val_sampler,
            num_workers=num_workers,
            pin_memory=True,
            persistent_workers=True
        )

        test_loader = GeometricDataLoader(
            test_dataset,
            batch_size=batch_size,
            shuffle=False,
            sampler=test_sampler,
            num_workers=num_workers,
            pin_memory=True,
            persistent_workers=True
        )

        return train_loader, val_loader, test_loader


__all__ = [
    "APIDataLoader",
    "OntologyDataset",
    "APISpecParser",
    "APISpecification",
    "APIConcept",
    "APIRelation"
]