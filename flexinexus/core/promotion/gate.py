"""
Promotion Gate System - Automated Quality-Based Promotion Decisions.

This module implements a production-grade promotion gate system that
automatically decides whether an ontology mapping version should be
promoted to production based on rigorous quality metrics.

Key Features:
- Multi-metric evaluation (Precision, Recall, Abstain-rate, Unknown-rate)
- Configurable thresholds
- Detailed reasoning for decisions
- Audit trail support
- Prometheus metrics integration

Architecture:
    Metrics → Gate → Decision (PROMOTE/BLOCK/HOLD) → Audit

Example:
    >>> gate = PromotionGate()
    >>> metrics = SemanticMetrics(precision=0.98, recall=0.96, ...)
    >>> decision = gate.decide_promotion(metrics)
    >>> if decision.should_promote:
    ...     deploy_to_production()
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)


class PromotionStatus(str, Enum):
    """
    Status of promotion decision.
    
    - PROMOTE: Quality metrics exceed thresholds, safe to promote
    - BLOCK: Quality metrics below thresholds, promotion blocked
    - HOLD: Metrics borderline, requires manual review
    """
    PROMOTE = "promote"
    BLOCK = "block"
    HOLD = "hold"


class QualityThresholds(BaseModel):
    """
    Configurable quality thresholds for promotion decisions.
    
    These thresholds define the minimum acceptable quality for
    promoting an ontology mapping to production.
    
    Attributes:
        min_precision: Minimum Precision@semantic (default: 0.97 = 97%)
        min_recall: Minimum Recall@semantic (default: 0.90 = 90%)
        max_abstain_rate: Maximum abstain rate (default: 0.08 = 8%)
        max_unknown_rate: Maximum unknown rate (default: 0.05 = 5%)
        min_f1: Minimum F1-score (default: 0.93 = 93%)
        min_support: Minimum number of test cases (default: 20)
    
    Example:
        >>> thresholds = QualityThresholds(
        ...     min_precision=0.99,  # 99% precision required
        ...     max_abstain_rate=0.05  # Max 5% abstentions
        ... )
    """
    
    min_precision: float = Field(
        default=0.97,
        ge=0.0,
        le=1.0,
        description="Minimum Precision@semantic (0.0-1.0)"
    )
    
    min_recall: float = Field(
        default=0.90,
        ge=0.0,
        le=1.0,
        description="Minimum Recall@semantic (0.0-1.0)"
    )
    
    max_abstain_rate: float = Field(
        default=0.08,
        ge=0.0,
        le=1.0,
        description="Maximum abstain rate (0.0-1.0)"
    )
    
    max_unknown_rate: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Maximum unknown rate (0.0-1.0)"
    )
    
    min_f1: float = Field(
        default=0.93,
        ge=0.0,
        le=1.0,
        description="Minimum F1-score (0.0-1.0)"
    )
    
    min_support: int = Field(
        default=20,
        ge=1,
        description="Minimum number of test cases"
    )
    
    # Threshold for HOLD status (borderline cases)
    precision_hold_buffer: float = Field(
        default=0.02,
        ge=0.0,
        le=0.1,
        description="Buffer zone for HOLD decisions (default: 2%)"
    )
    
    @field_validator("min_precision", "min_recall", "min_f1", mode="after")
    @classmethod
    def validate_min_thresholds(cls, value: float) -> float:
        """Ensure minimum thresholds are reasonable."""
        if value < 0.5:
            logger.warning(f"Threshold {value} is very low (<50%), consider increasing")
        return value
    
    @field_validator("max_abstain_rate", "max_unknown_rate", mode="after")
    @classmethod
    def validate_max_thresholds(cls, value: float) -> float:
        """Ensure maximum thresholds are reasonable."""
        if value > 0.2:
            logger.warning(f"Threshold {value} is very high (>20%), consider decreasing")
        return value


@dataclass
class PromotionDecision:
    """
    Result of a promotion decision.
    
    Contains the decision status (PROMOTE/BLOCK/HOLD) along with
    detailed reasoning and audit trail information.
    
    Attributes:
        status: The promotion status
        reason: Human-readable explanation of the decision
        metrics_summary: Summary of key metrics
        failed_checks: List of checks that failed
        passed_checks: List of checks that passed
        recommendation: Actionable recommendation
        timestamp: When the decision was made
        metadata: Additional context information
    
    Properties:
        should_promote: True if status is PROMOTE
        should_block: True if status is BLOCK
        needs_review: True if status is HOLD
    """
    
    status: PromotionStatus
    reason: str
    metrics_summary: Dict[str, float]
    failed_checks: List[str] = field(default_factory=list)
    passed_checks: List[str] = field(default_factory=list)
    recommendation: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def should_promote(self) -> bool:
        """True if the decision is to promote."""
        return self.status == PromotionStatus.PROMOTE
    
    @property
    def should_block(self) -> bool:
        """True if the decision is to block."""
        return self.status == PromotionStatus.BLOCK
    
    @property
    def needs_review(self) -> bool:
        """True if the decision requires manual review."""
        return self.status == PromotionStatus.HOLD
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert decision to dictionary format."""
        return {
            "status": self.status.value,
            "should_promote": self.should_promote,
            "reason": self.reason,
            "metrics_summary": self.metrics_summary,
            "failed_checks": self.failed_checks,
            "passed_checks": self.passed_checks,
            "recommendation": self.recommendation,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }
    
    def __str__(self) -> str:
        """Human-readable representation."""
        status_emoji = {
            PromotionStatus.PROMOTE: "✅",
            PromotionStatus.BLOCK: "❌",
            PromotionStatus.HOLD: "⏸️",
        }
        emoji = status_emoji.get(self.status, "❓")
        return f"{emoji} {self.status.value.upper()}: {self.reason}"


class PromotionGate:
    """
    Automated promotion gate for quality-based deployment decisions.
    
    The PromotionGate evaluates semantic metrics against configurable
    thresholds to determine if an ontology mapping is production-ready.
    
    Decision Logic:
        1. Check minimum support (enough test cases)
        2. Evaluate Precision@semantic
        3. Evaluate Recall@semantic
        4. Evaluate F1-score
        5. Check Abstain-rate (system uncertainty)
        6. Check Unknown-rate (mapping coverage)
        7. Make final decision (PROMOTE/BLOCK/HOLD)
    
    Usage:
        >>> from flexinexus.core.metrics import SemanticMetrics
        >>> 
        >>> gate = PromotionGate()
        >>> metrics = SemanticMetrics(precision=0.98, recall=0.95, ...)
        >>> 
        >>> decision = gate.decide_promotion(metrics)
        >>> print(decision)
        ✅ PROMOTE: All quality checks passed
        
        >>> if decision.should_promote:
        ...     deploy_to_production()
    
    Thread Safety:
        This class is thread-safe and can be used concurrently.
    """
    
    def __init__(
        self,
        thresholds: Optional[QualityThresholds] = None,
        strict_mode: bool = False,
    ):
        """
        Initialize the promotion gate.
        
        Args:
            thresholds: Custom quality thresholds (uses defaults if None)
            strict_mode: If True, uses stricter thresholds and no HOLD status
        """
        self.thresholds = thresholds or QualityThresholds()
        self.strict_mode = strict_mode
        
        if self.strict_mode:
            logger.info("PromotionGate initialized in STRICT mode")
            # In strict mode, increase thresholds slightly
            self.thresholds.min_precision = min(0.99, self.thresholds.min_precision + 0.02)
            self.thresholds.max_abstain_rate = max(0.05, self.thresholds.max_abstain_rate - 0.02)
        
        logger.info(
            f"PromotionGate initialized: "
            f"precision≥{self.thresholds.min_precision:.2%}, "
            f"abstain≤{self.thresholds.max_abstain_rate:.2%}"
        )
    
    def decide_promotion(
        self,
        metrics: Any,  # SemanticMetrics but avoid circular import
        version: Optional[str] = None,
        platform: Optional[str] = None,
    ) -> PromotionDecision:
        """
        Decide whether to promote based on quality metrics.
        
        Args:
            metrics: SemanticMetrics instance with quality metrics
            version: Version identifier (for audit trail)
            platform: Platform identifier (for audit trail)
        
        Returns:
            PromotionDecision with status and detailed reasoning
        
        Example:
            >>> decision = gate.decide_promotion(metrics, version="v1.2.0", platform="shopify")
            >>> if decision.should_promote:
            ...     print(f"Promoting {version} for {platform}")
        """
        logger.info(
            f"Evaluating promotion decision: version={version}, platform={platform}"
        )
        
        # Extract metrics
        precision = metrics.precision
        recall = metrics.recall
        f1 = metrics.f1
        abstain_rate = metrics.abstain_rate
        unknown_rate = metrics.unknown_rate
        support = metrics.support
        
        # Build metrics summary
        metrics_summary = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "abstain_rate": abstain_rate,
            "unknown_rate": unknown_rate,
            "support": support,
        }
        
        # Initialize check results
        failed_checks: List[str] = []
        passed_checks: List[str] = []
        
        # Check 1: Minimum support
        if support < self.thresholds.min_support:
            failed_checks.append(
                f"Support {support} < {self.thresholds.min_support} (insufficient test cases)"
            )
        else:
            passed_checks.append(f"Support: {support} test cases ✅")
        
        # Check 2: Precision
        if precision < self.thresholds.min_precision:
            failed_checks.append(
                f"Precision {precision:.2%} < {self.thresholds.min_precision:.2%}"
            )
        elif precision < self.thresholds.min_precision + self.thresholds.precision_hold_buffer:
            # Borderline precision (HOLD zone)
            passed_checks.append(f"Precision: {precision:.2%} (borderline) ⚠️")
        else:
            passed_checks.append(f"Precision: {precision:.2%} ✅")
        
        # Check 3: Recall
        if recall < self.thresholds.min_recall:
            failed_checks.append(
                f"Recall {recall:.2%} < {self.thresholds.min_recall:.2%}"
            )
        else:
            passed_checks.append(f"Recall: {recall:.2%} ✅")
        
        # Check 4: F1-score
        if f1 < self.thresholds.min_f1:
            failed_checks.append(
                f"F1-score {f1:.2%} < {self.thresholds.min_f1:.2%}"
            )
        else:
            passed_checks.append(f"F1-score: {f1:.2%} ✅")
        
        # Check 5: Abstain rate
        if abstain_rate > self.thresholds.max_abstain_rate:
            failed_checks.append(
                f"Abstain-rate {abstain_rate:.2%} > {self.thresholds.max_abstain_rate:.2%} "
                "(system too uncertain)"
            )
        else:
            passed_checks.append(f"Abstain-rate: {abstain_rate:.2%} ✅")
        
        # Check 6: Unknown rate
        if unknown_rate > self.thresholds.max_unknown_rate:
            failed_checks.append(
                f"Unknown-rate {unknown_rate:.2%} > {self.thresholds.max_unknown_rate:.2%} "
                "(poor mapping coverage)"
            )
        else:
            passed_checks.append(f"Unknown-rate: {unknown_rate:.2%} ✅")
        
        # Make final decision
        decision = self._make_decision(
            failed_checks=failed_checks,
            passed_checks=passed_checks,
            metrics_summary=metrics_summary,
            precision=precision,
            version=version,
            platform=platform,
        )
        
        # Log decision
        logger.info(
            f"Promotion decision: {decision.status.value.upper()} - {decision.reason}"
        )
        
        if failed_checks:
            logger.warning(f"Failed checks: {', '.join(failed_checks)}")
        
        return decision
    
    def _make_decision(
        self,
        failed_checks: List[str],
        passed_checks: List[str],
        metrics_summary: Dict[str, float],
        precision: float,
        version: Optional[str],
        platform: Optional[str],
    ) -> PromotionDecision:
        """
        Make final promotion decision based on check results.
        
        Logic:
            - No failed checks → PROMOTE
            - Any critical failed checks → BLOCK
            - Borderline precision only → HOLD (unless strict mode)
            - Multiple failed checks → BLOCK
        """
        # Build metadata
        metadata = {}
        if version:
            metadata["version"] = version
        if platform:
            metadata["platform"] = platform
        metadata["strict_mode"] = self.strict_mode
        
        # No failed checks → PROMOTE
        if not failed_checks:
            return PromotionDecision(
                status=PromotionStatus.PROMOTE,
                reason="All quality checks passed. Safe to promote to production.",
                metrics_summary=metrics_summary,
                passed_checks=passed_checks,
                recommendation="Deploy to production immediately.",
                metadata=metadata,
            )
        
        # Multiple failed checks → BLOCK
        if len(failed_checks) >= 2:
            return PromotionDecision(
                status=PromotionStatus.BLOCK,
                reason=f"Multiple quality checks failed ({len(failed_checks)} failures).",
                metrics_summary=metrics_summary,
                failed_checks=failed_checks,
                passed_checks=passed_checks,
                recommendation="Do not deploy. Review ontology mappings and re-run tests.",
                metadata=metadata,
            )
        
        # Single failed check - determine severity
        failed_check = failed_checks[0]
        
        # Critical failures → BLOCK
        if any(keyword in failed_check.lower() for keyword in ["support", "f1-score"]):
            return PromotionDecision(
                status=PromotionStatus.BLOCK,
                reason=f"Critical quality check failed: {failed_check}",
                metrics_summary=metrics_summary,
                failed_checks=failed_checks,
                passed_checks=passed_checks,
                recommendation="Do not deploy. Address critical issues first.",
                metadata=metadata,
            )
        
        # Borderline precision → HOLD (unless strict mode)
        if "precision" in failed_check.lower():
            is_borderline = (
                precision >= self.thresholds.min_precision and
                precision < self.thresholds.min_precision + self.thresholds.precision_hold_buffer
            )
            
            if is_borderline and not self.strict_mode:
                return PromotionDecision(
                    status=PromotionStatus.HOLD,
                    reason=f"Precision is borderline ({precision:.2%}). Manual review recommended.",
                    metrics_summary=metrics_summary,
                    failed_checks=failed_checks,
                    passed_checks=passed_checks,
                    recommendation="Request manual review before deploying.",
                    metadata=metadata,
                )
        
        # All other single failures → BLOCK
        return PromotionDecision(
            status=PromotionStatus.BLOCK,
            reason=f"Quality check failed: {failed_check}",
            metrics_summary=metrics_summary,
            failed_checks=failed_checks,
            passed_checks=passed_checks,
            recommendation="Do not deploy. Fix issues and re-test.",
            metadata=metadata,
        )
    
    def batch_decide(
        self,
        metrics_list: List[Any],
        versions: Optional[List[str]] = None,
        platforms: Optional[List[str]] = None,
    ) -> List[PromotionDecision]:
        """
        Make promotion decisions for multiple metrics in batch.
        
        Args:
            metrics_list: List of SemanticMetrics instances
            versions: Optional list of version identifiers
            platforms: Optional list of platform identifiers
        
        Returns:
            List of PromotionDecision instances
        
        Example:
            >>> decisions = gate.batch_decide(
            ...     metrics_list=[metrics1, metrics2, metrics3],
            ...     platforms=["shopify", "ebay", "mirakl"]
            ... )
            >>> promote_count = sum(1 for d in decisions if d.should_promote)
        """
        if versions is None:
            versions = [None] * len(metrics_list)
        if platforms is None:
            platforms = [None] * len(metrics_list)
        
        decisions = []
        for metrics, version, platform in zip(metrics_list, versions, platforms):
            decision = self.decide_promotion(metrics, version, platform)
            decisions.append(decision)
        
        logger.info(
            f"Batch decision completed: "
            f"{sum(1 for d in decisions if d.should_promote)}/{len(decisions)} promote, "
            f"{sum(1 for d in decisions if d.should_block)}/{len(decisions)} block, "
            f"{sum(1 for d in decisions if d.needs_review)}/{len(decisions)} hold"
        )
        
        return decisions

