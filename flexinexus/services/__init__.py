"""
FlexiNexus Services - Backward compatibility aliases.

For compatibility, this module re-exports services from core.services.
Prefer importing directly from flexinexus.core.services in new code.
"""

# Re-export core services for backward compatibility
from flexinexus.core.services.ontology import (
    load_concepts,
    detect_interests,
    warmup_ontology,
    default_ontology,
)

from flexinexus.core.services.llm_enhanced import (
    EnhancedLLMService,
    get_enhanced_llm_service,
)

__all__ = [
    # Ontology
    'load_concepts',
    'detect_interests',
    'warmup_ontology',
    'default_ontology',

    # LLM
    'EnhancedLLMService',
    'get_enhanced_llm_service',
]
