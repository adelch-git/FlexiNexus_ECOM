"""
FlexiNexus Machine Learning Module

Revolutionary ML capabilities for universal API integration:
- Neural Ontology Networks (Graph Neural Networks)
- Domain classification (BERT + Transformers)
- Learning-to-Rank (LightGBM)
- Semantic embeddings and similarity
- API capability classification
- Model training pipelines
- ONNX inference engines
"""

from .domain_classifier import DomainClassifierModel, DomainClassifierONNX, get_domain_classifier
from .learning_to_rank import (
    LearningToRankModel,
    LearningToRankTrainer,
    FeatureExtractor,
    get_l2r_model,
)
from .api_classifier import (
    APICapabilityClassifier,
    APIClassificationResult,
    APICapability,
    APICategory,
    get_api_classifier,
)

# Neural Ontology Networks (Future imports - will be implemented)
try:
    from .neural_ontology import NeuralOntologyNetwork, OntologyGNN
    from .embedding_engine import EmbeddingEngine, SemanticSimilarity
    _neural_ontology_available = True
except ImportError:
    _neural_ontology_available = False

__all__ = [
    # Domain classification
    "DomainClassifierModel",
    "DomainClassifierONNX",
    "get_domain_classifier",

    # Learning-to-Rank
    "LearningToRankModel",
    "LearningToRankTrainer",
    "FeatureExtractor",
    "get_l2r_model",

    # API Capability Classifier
    "APICapabilityClassifier",
    "APIClassificationResult",
    "APICapability",
    "APICategory",
    "get_api_classifier",
]

# Add Neural Ontology exports if available
if _neural_ontology_available:
    __all__.extend([
        "NeuralOntologyNetwork",
        "OntologyGNN",
        "EmbeddingEngine",
        "SemanticSimilarity"
    ])

