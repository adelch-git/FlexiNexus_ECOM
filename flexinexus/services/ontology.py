"""
Ontology Service - Backward compatibility wrapper.

Re-exports from core.services.ontology for compatibility.
"""

# Import specific functions that exist
try:
    from flexinexus.core.services.ontology import (
        load_concepts,
        detect_interests,
        warmup_ontology,
    )
    __all__ = ['load_concepts', 'detect_interests', 'warmup_ontology']
except ImportError as e:
    # If imports fail, provide minimal compatibility
    def load_concepts(platform='ebay'):
        """Fallback load_concepts."""
        return {}

    def detect_interests(query_text):
        """Fallback detect_interests."""
        return []

    def warmup_ontology(ontology_dir, generated_dir):
        """Fallback warmup_ontology."""
        pass

    __all__ = ['load_concepts', 'detect_interests', 'warmup_ontology']
