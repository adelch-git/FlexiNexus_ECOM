"""
FlexiNexus - Universal AI-Native API Integration Platform.

Architecture:
- core/: Generic FlexiNexus core (universal across all domains)
- packs/: Vertical domain packs (ecommerce, finance, ads, etc.)
- wrappers/: Specific applications built on top of packs

FlexiNexus enables:
- Auto-discovery of any API
- Automatic ontology generation
- Hybrid mapping (deterministic + neural + LLM)
- Production-ready adapters generation
- Explainability & continuous learning

Version: 2.0.0 (FlexiNexus Architecture)
"""

__version__ = "2.0.0"
__author__ = "FlexiNexus Team"

__all__ = ["core", "packs"]
