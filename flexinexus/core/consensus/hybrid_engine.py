"""
Hybrid Consensus Engine - Core Intelligence FlexiNexus.

THE BREAKTHROUGH: Fusion intelligente Deterministic + Neural Ontology + LLM
avec abstain logic et explainability complète.

Architecture:
- Weighted fusion: 0.6*det + 0.3*neural + 0.1*llm (configurable par API)
- Thresholds: accept ≥0.85, abstain <0.70
- Explainability: scores détaillés, features, sources
- Production-ready: async, metrics, error handling
"""

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS & CONSTANTS
# ============================================================================

class ConsensusDecision(str, Enum):
    """Decision types for consensus engine."""
    ACCEPT = "accept"  # High confidence: use this mapping
    ABSTAIN = "abstain"  # Low confidence: require human validation
    SUGGEST = "suggest"  # Medium confidence: propose but allow override


class ConsensusSource(str, Enum):
    """Sources contributing to consensus."""
    DETERMINISTIC = "deterministic"  # Rule-based matcher
    NEURAL_ONTOLOGY = "neural_ontology"  # GNN predictions
    LLM_COPILOT = "llm_copilot"  # LLM classifier
    EMPIRICAL = "empirical"  # Sample-based validation


# ============================================================================
# CONFIGURATION
# ============================================================================

class ConsensusConfig(BaseModel):
    """
    Configuration for consensus fusion weights and thresholds.

    Tunable per API/version for optimal results.
    """

    # Fusion weights (must sum to 1.0)
    # UPDATED per FlexiNexus_Vision.ini: Déterministe + LLM (Neural en option)
    weight_deterministic: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Weight for deterministic matcher (rule-based)"
    )
    weight_neural: float = Field(
        default=0.0,  # CHANGED: Neural disabled by default (option future)
        ge=0.0,
        le=1.0,
        description="Weight for neural ontology network (GNN) - OPTIONAL"
    )
    weight_llm: float = Field(
        default=0.4,  # CHANGED: Increased from 0.1 to 0.4 (0.6 det + 0.4 llm)
        ge=0.0,
        le=1.0,
        description="Weight for LLM copilot (classifier)"
    )

    # Decision thresholds
    threshold_accept: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Minimum score for automatic accept"
    )
    threshold_abstain: float = Field(
        default=0.70,
        ge=0.0,
        le=1.0,
        description="Below this score, abstain (require human)"
    )

    # Source availability (graceful degradation)
    enable_neural: bool = Field(
        default=False,  # CHANGED: Neural disabled by default per Vision
        description="Use neural ontology if available (OPTIONAL - future)"
    )
    enable_llm: bool = Field(
        default=True,
        description="Use LLM copilot if available"
    )

    # API-specific configuration
    api_name: Optional[str] = Field(
        default=None,
        description="API name for specific tuning (e.g., 'shopify', 'stripe')"
    )
    api_version: Optional[str] = Field(
        default=None,
        description="API version (e.g., '2024-01', 'v3')"
    )

    def validate_weights(self) -> bool:
        """Validate that weights sum to 1.0 (with tolerance)."""
        total = self.weight_deterministic + self.weight_neural + self.weight_llm
        return abs(total - 1.0) < 0.001

    def normalize_weights(self) -> None:
        """Normalize weights to sum to 1.0."""
        total = self.weight_deterministic + self.weight_neural + self.weight_llm
        if total > 0:
            self.weight_deterministic /= total
            self.weight_neural /= total
            self.weight_llm /= total


# ============================================================================
# RESULT MODELS
# ============================================================================

class SourceScore(BaseModel):
    """Score from individual consensus source."""

    source: ConsensusSource
    score: float = Field(..., ge=0.0, le=1.0)
    confidence: str = Field(..., description="low|medium|high")
    available: bool = Field(default=True, description="Source was available")
    latency_ms: Optional[float] = Field(default=None, description="Inference latency")
    features: Dict[str, Any] = Field(
        default_factory=dict,
        description="Features contributing to score"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional context"
    )


class ConsensusResult(BaseModel):
    """
    Complete result from consensus engine.

    Production-grade with full explainability and traceability.
    """

    # Field mapping
    field_name: str = Field(..., description="Source API field name")
    concept_name: str = Field(..., description="Target ontology concept")

    # Decision
    decision: ConsensusDecision
    final_score: float = Field(..., ge=0.0, le=1.0)
    confidence: str = Field(..., description="low|medium|high")

    # Source scores
    source_scores: List[SourceScore]

    # Explainability
    rationale: str = Field(..., description="Human-readable explanation")
    features_used: List[str] = Field(
        default_factory=list,
        description="Features that influenced decision"
    )

    # Abstain handling
    abstain_reason: Optional[str] = Field(
        default=None,
        description="Why we abstained (if decision == ABSTAIN)"
    )
    suggestions: List[str] = Field(
        default_factory=list,
        description="Suggestions for improving confidence"
    )
    human_review_required: bool = Field(
        default=False,
        description="Flag for human validation"
    )

    # Configuration used
    config: ConsensusConfig

    # Metadata
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    latency_ms: Optional[float] = Field(default=None, description="Total latency")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# ============================================================================
# HYBRID CONSENSUS ENGINE
# ============================================================================

class HybridConsensusEngine:
    """
    Core Hybrid Consensus Engine - FlexiNexus Intelligence.

    Fuses Deterministic + Neural Ontology + LLM predictions with
    configurable weights and abstain logic.

    Usage:
        engine = HybridConsensusEngine(config)
        result = await engine.compute_consensus(
            field_name="product.price",
            concept_name="Product.price",
            deterministic_score=0.95,
            neural_score=0.88,
            llm_score=0.75
        )
    """

    def __init__(
        self,
        config: Optional[ConsensusConfig] = None,
        deterministic_engine: Optional[Any] = None,
        neural_engine: Optional[Any] = None,
        llm_engine: Optional[Any] = None
    ):
        """
        Initialize consensus engine with configuration and source engines.

        Args:
            config: Consensus configuration (weights, thresholds)
            deterministic_engine: Rule-based matcher
            neural_engine: Neural Ontology Network
            llm_engine: LLM Copilot classifier
        """
        self.config = config or ConsensusConfig()

        # Validate and normalize weights
        if not self.config.validate_weights():
            logger.warning(
                f"Weights don't sum to 1.0, normalizing: "
                f"{self.config.weight_deterministic + self.config.weight_neural + self.config.weight_llm}"
            )
            self.config.normalize_weights()

        # Source engines (optional for graceful degradation)
        self.deterministic_engine = deterministic_engine
        self.neural_engine = neural_engine
        self.llm_engine = llm_engine

        logger.info(
            f"✅ HybridConsensusEngine initialized: "
            f"weights=[det={self.config.weight_deterministic:.2f}, "
            f"neural={self.config.weight_neural:.2f}, "
            f"llm={self.config.weight_llm:.2f}], "
            f"thresholds=[accept={self.config.threshold_accept:.2f}, "
            f"abstain={self.config.threshold_abstain:.2f}]"
        )

    async def compute_consensus(
        self,
        field_name: str,
        concept_name: str,
        deterministic_score: Optional[float] = None,
        neural_score: Optional[float] = None,
        llm_score: Optional[float] = None,
        deterministic_features: Optional[Dict[str, Any]] = None,
        neural_features: Optional[Dict[str, Any]] = None,
        llm_features: Optional[Dict[str, Any]] = None
    ) -> ConsensusResult:
        """
        Compute consensus score from multiple sources with weighted fusion.

        Args:
            field_name: Source API field name
            concept_name: Target ontology concept
            deterministic_score: Score from rule-based matcher (0-1)
            neural_score: Score from Neural Ontology Network (0-1)
            llm_score: Score from LLM Copilot (0-1)
            *_features: Features dict for explainability

        Returns:
            ConsensusResult with decision, scores, and explainability
        """
        start_time = datetime.utcnow()
        source_scores = []

        # ========================================================================
        # STEP 1: Collect source scores
        # ========================================================================

        # Deterministic (always available)
        if deterministic_score is not None:
            source_scores.append(SourceScore(
                source=ConsensusSource.DETERMINISTIC,
                score=deterministic_score,
                confidence=self._score_to_confidence(deterministic_score),
                available=True,
                features=deterministic_features or {},
                metadata={"engine": "rule_based"}
            ))

        # Neural Ontology (optional)
        if neural_score is not None and self.config.enable_neural:
            source_scores.append(SourceScore(
                source=ConsensusSource.NEURAL_ONTOLOGY,
                score=neural_score,
                confidence=self._score_to_confidence(neural_score),
                available=True,
                features=neural_features or {},
                metadata={"engine": "gnn"}
            ))
        elif self.config.enable_neural:
            logger.warning(f"⚠️ Neural Ontology unavailable for {field_name}")
            source_scores.append(SourceScore(
                source=ConsensusSource.NEURAL_ONTOLOGY,
                score=0.0,
                confidence="low",
                available=False,
                metadata={"reason": "neural_engine_unavailable"}
            ))

        # LLM Copilot (optional)
        # If llm_score not provided but llm_engine available, compute it
        if llm_score is None and self.config.enable_llm and self.llm_engine is not None:
            try:
                llm_start = datetime.utcnow()
                llm_score, llm_features = await self.llm_engine.compute_mapping_score(
                    field_name=field_name,
                    concept_name=concept_name
                )
                llm_latency = (datetime.utcnow() - llm_start).total_seconds() * 1000
                if llm_features is None:
                    llm_features = {}
                llm_features["latency_ms"] = llm_latency
                logger.debug(f"LLM Copilot computed: {field_name} → {concept_name} = {llm_score:.3f}")
            except Exception as e:
                logger.warning(f"LLM Copilot failed for {field_name}: {e}")
                llm_score = None
                llm_features = {"error": str(e)}
        
        if llm_score is not None and self.config.enable_llm:
            source_scores.append(SourceScore(
                source=ConsensusSource.LLM_COPILOT,
                score=llm_score,
                confidence=self._score_to_confidence(llm_score),
                available=True,
                features=llm_features or {},
                metadata={"engine": "llm_classifier"}
            ))
        elif self.config.enable_llm:
            logger.debug(f"LLM Copilot unavailable for {field_name}")
            source_scores.append(SourceScore(
                source=ConsensusSource.LLM_COPILOT,
                score=0.0,
                confidence="low",
                available=False,
                metadata={"reason": "llm_engine_unavailable"}
            ))

        # ========================================================================
        # STEP 2: Compute weighted fusion
        # ========================================================================

        final_score = self._compute_weighted_score(
            deterministic_score=deterministic_score or 0.0,
            neural_score=neural_score or 0.0,
            llm_score=llm_score or 0.0
        )

        # ========================================================================
        # STEP 3: Make decision based on thresholds
        # ========================================================================

        decision, rationale, abstain_reason, suggestions = self._make_decision(
            final_score=final_score,
            field_name=field_name,
            concept_name=concept_name,
            source_scores=source_scores
        )

        # ========================================================================
        # STEP 4: Extract features for explainability
        # ========================================================================

        features_used = self._extract_features(
            deterministic_features,
            neural_features,
            llm_features
        )

        # ========================================================================
        # STEP 5: Build result
        # ========================================================================

        latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

        result = ConsensusResult(
            field_name=field_name,
            concept_name=concept_name,
            decision=decision,
            final_score=final_score,
            confidence=self._score_to_confidence(final_score),
            source_scores=source_scores,
            rationale=rationale,
            features_used=features_used,
            abstain_reason=abstain_reason,
            suggestions=suggestions,
            human_review_required=(decision == ConsensusDecision.ABSTAIN),
            config=self.config,
            latency_ms=latency_ms
        )

        logger.info(
            f"✅ Consensus [{decision.value}]: {field_name} → {concept_name} "
            f"(score={final_score:.3f}, confidence={result.confidence})"
        )

        return result

    def _compute_weighted_score(
        self,
        deterministic_score: float,
        neural_score: float,
        llm_score: float
    ) -> float:
        """
        Compute weighted fusion of source scores with dynamic normalization.

        When sources are unavailable (score=0), their weights are redistributed
        proportionally to available sources to maintain score scale.

        Formula: score_fused = Σ(w_i * score_i) / Σ(w_i for available sources)
        """
        # Collect active weights and scores
        weights = []
        scores = []
        
        # Deterministic (always available)
        weights.append(self.config.weight_deterministic)
        scores.append(deterministic_score)
        
        # Neural (optional)
        if self.config.enable_neural and self.neural_engine is not None:
            weights.append(self.config.weight_neural)
            scores.append(neural_score)
        
        # LLM (optional)
        if self.config.enable_llm and self.llm_engine is not None:
            weights.append(self.config.weight_llm)
            scores.append(llm_score)
        
        # Compute normalized weighted sum
        total_weight = sum(weights)
        if total_weight == 0:
            return 0.0
        
        weighted_sum = sum(w * s for w, s in zip(weights, scores))
        normalized_score = weighted_sum / total_weight
        
        # Clamp to [0, 1]
        return max(0.0, min(1.0, normalized_score))

    def _make_decision(
        self,
        final_score: float,
        field_name: str,
        concept_name: str,
        source_scores: List[SourceScore]
    ) -> tuple[ConsensusDecision, str, Optional[str], List[str]]:
        """
        Make decision based on thresholds and source availability.

        Returns:
            (decision, rationale, abstain_reason, suggestions)
        """
        # ACCEPT: High confidence
        if final_score >= self.config.threshold_accept:
            decision = ConsensusDecision.ACCEPT
            rationale = (
                f"High confidence mapping (score={final_score:.3f} ≥ "
                f"{self.config.threshold_accept:.2f}). "
                f"Sources agree: {self._format_sources(source_scores)}"
            )
            return decision, rationale, None, []

        # ABSTAIN: Low confidence
        elif final_score < self.config.threshold_abstain:
            decision = ConsensusDecision.ABSTAIN
            abstain_reason = (
                f"Low confidence score ({final_score:.3f} < "
                f"{self.config.threshold_abstain:.2f})"
            )

            # Generate suggestions
            suggestions = []

            # Check missing sources
            unavailable_sources = [
                s.source.value for s in source_scores if not s.available
            ]
            if unavailable_sources:
                suggestions.append(
                    f"Enable missing sources: {', '.join(unavailable_sources)}"
                )

            # Check low individual scores
            low_scores = [
                (s.source.value, s.score) for s in source_scores
                if s.available and s.score < 0.70
            ]
            if low_scores:
                suggestions.append(
                    f"Review low scores: {', '.join(f'{s[0]}={s[1]:.2f}' for s in low_scores)}"
                )

            suggestions.append(
                f"Add manual mapping rule for field '{field_name}'"
            )
            suggestions.append(
                "Provide more sample data for validation"
            )

            rationale = (
                f"ABSTAINING due to low confidence. "
                f"Human review required for {field_name} → {concept_name}"
            )

            return decision, rationale, abstain_reason, suggestions

        # SUGGEST: Medium confidence
        else:
            decision = ConsensusDecision.SUGGEST
            rationale = (
                f"Medium confidence mapping (score={final_score:.3f}, "
                f"threshold: {self.config.threshold_abstain:.2f}-{self.config.threshold_accept:.2f}). "
                f"Suggested but allow user override."
            )
            suggestions = [
                "Review mapping for accuracy",
                "Consider adding manual validation"
            ]
            return decision, rationale, None, suggestions

    def _score_to_confidence(self, score: float) -> str:
        """Convert numeric score to confidence label."""
        if score >= 0.85:
            return "high"
        elif score >= 0.70:
            return "medium"
        else:
            return "low"

    def _format_sources(self, source_scores: List[SourceScore]) -> str:
        """Format source scores for rationale."""
        available = [
            f"{s.source.value}={s.score:.2f}"
            for s in source_scores
            if s.available
        ]
        return ", ".join(available)

    def _extract_features(
        self,
        det_features: Optional[Dict[str, Any]],
        neural_features: Optional[Dict[str, Any]],
        llm_features: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Extract feature names for explainability."""
        features = []

        if det_features:
            features.extend(det_features.keys())
        if neural_features:
            features.extend(neural_features.keys())
        if llm_features:
            features.extend(llm_features.keys())

        return list(set(features))  # Unique features


# ============================================================================
# FACTORY & HELPERS
# ============================================================================

def create_consensus_engine(
    api_name: Optional[str] = None,
    api_version: Optional[str] = None,
    config: Optional[ConsensusConfig] = None
) -> HybridConsensusEngine:
    """
    Factory to create consensus engine with optional API-specific config.

    Args:
        api_name: API name for tuning (e.g., 'shopify', 'stripe')
        api_version: API version (e.g., '2024-01', 'v3')
        config: Custom configuration (overrides defaults)

    Returns:
        Configured HybridConsensusEngine
    """
    if config is None:
        config = ConsensusConfig(
            api_name=api_name,
            api_version=api_version
        )

    # Future enhancement: Load API-specific tuning from YAML configs
    # Example: config/consensus/shopify_2024_01.yml
    # This would allow per-platform weight customization

    return HybridConsensusEngine(config=config)
