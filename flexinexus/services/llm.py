"""
LLM Service - Backward compatibility wrapper.

Re-exports from core.services.llm_enhanced for compatibility.
"""

from flexinexus.core.services.llm_enhanced import (
    EnhancedLLMService,
    get_enhanced_llm_service,
)

__all__ = [
    'EnhancedLLMService',
    'get_enhanced_llm_service',
]
