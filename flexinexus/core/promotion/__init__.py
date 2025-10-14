"""
Promotion Gate System.

This module provides automated promotion decision making based on
quality metrics. It ensures only high-quality ontology mappings
are promoted to production.

Components:
- PromotionGate: Main decision engine
- PromotionDecision: Decision result with reasoning
- QualityThresholds: Configurable quality thresholds

Usage:
    from flexinexus.core.promotion import PromotionGate, QualityThresholds
    
    gate = PromotionGate(thresholds=QualityThresholds())
    decision = gate.decide_promotion(metrics)
    
    if decision.should_promote:
        print(f"✅ PROMOTE: {decision.reason}")
    else:
        print(f"❌ BLOCK: {decision.reason}")
"""

from .gate import (
    PromotionGate,
    PromotionDecision,
    PromotionStatus,
    QualityThresholds,
)

__all__ = [
    "PromotionGate",
    "PromotionDecision",
    "PromotionStatus",
    "QualityThresholds",
]

