"""
Generation module for automatic adapter and ontology generation.

This module implements the vision of "zero-config auto-generation" from FlexiNexus,
enabling URL → Adapter + Ontology transformation without manual code.
"""

from .adapter_generator import AdapterGenerator
from .template_engine import TemplateEngine

__all__ = ["AdapterGenerator", "TemplateEngine"]