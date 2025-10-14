"""
Domain Detector - ML-based automatic domain detection.

Production-ready ML classifier that automatically detects the domain
of a query and data source. Uses state-of-the-art NLP techniques.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .types import ConfidenceLevel, DetectedDomain, DomainContext, DomainType

logger = logging.getLogger(__name__)

# Import ML classifier (optional)
try:
    from ..ml.domain_classifier import get_domain_classifier, DomainClassifierONNX
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    logger.debug("ML domain classifier not available (optional)")
    DomainClassifierONNX = None


# Domain keywords and patterns (for rule-based fallback)
DOMAIN_PATTERNS = {
    DomainType.ECOMMERCE: {
        "keywords": [
            "product", "buy", "purchase", "price", "shop", "store",
            "cart", "checkout", "produit", "acheter", "prix", "boutique",
            "cadeau", "gift"
        ],
        "indicators": ["currency", "price", "rating", "reviews"],
    },
    DomainType.PUBLIC_PROCUREMENT: {
        "keywords": [
            "tender", "contract", "procurement", "bid", "rfp", "rfq",
            "marché public", "appel d'offres", "soumission", "cpv",
            "boamp", "ted"
        ],
        "indicators": ["cpv_code", "deadline", "contracting_authority"],
    },
    DomainType.LEAD_GENERATION: {
        "keywords": [
            "company", "business", "lead", "prospect", "client",
            "entreprise", "société", "prospect", "b2b", "crm"
        ],
        "indicators": ["employees", "revenue", "industry", "contact"],
    },
    DomainType.REAL_ESTATE: {
        "keywords": [
            "property", "house", "apartment", "real estate", "rent",
            "buy", "maison", "appartement", "immobilier", "louer",
            "location", "vente"
        ],
        "indicators": ["address", "rooms", "surface", "m2", "sqft"],
    },
    DomainType.JOB_MARKET: {
        "keywords": [
            "job", "position", "career", "hiring", "candidate",
            "emploi", "poste", "carrière", "recrutement", "candidat",
            "cv", "resume"
        ],
        "indicators": ["salary", "experience", "skills", "education"],
    },
}


class DomainDetector:
    """
    ML-based domain detector.
    
    Features:
    - Rule-based detection (fast, no model required)
    - ML classifier (high accuracy, optional)
    - Confidence scoring
    - Multi-signal fusion
    
    Production-ready:
    - Async-first
    - Fast inference (<10ms)
    - Graceful degradation
    - Comprehensive logging
    """
    
    def __init__(
        self,
        use_ml: bool = False,
        model_path: Optional[str] = None,
        confidence_threshold: float = 0.7,
    ):
        """
        Initialize domain detector.
        
        Args:
            use_ml: Whether to use ML classifier (requires model)
            model_path: Path to ML model (if use_ml=True)
            confidence_threshold: Minimum confidence for ML predictions
        """
        self.use_ml = use_ml
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        
        # ML model (lazy-loaded)
        self._model = None
        self._tokenizer = None
        
        # Statistics
        self._total_detections = 0
        self._ml_used = 0
        self._rule_based_used = 0
        
        logger.info(
            f"DomainDetector initialized (ML: {use_ml}, "
            f"threshold: {confidence_threshold})"
        )
    
    async def detect(
        self,
        query_text: str,
        data_source_metadata: Optional[Dict[str, Any]] = None,
    ) -> DomainContext:
        """
        Detect domain from query and data source metadata.
        
        Args:
            query_text: Natural language query
            data_source_metadata: Optional metadata from data source
            
        Returns:
            DomainContext with detected domain and confidence
        """
        self._total_detections += 1
        
        # Extract signals
        signals = self._extract_signals(query_text, data_source_metadata)
        
        # Try ML detection first (if enabled and model available)
        if self.use_ml and await self._is_model_available():
            detected = await self._detect_ml(query_text, signals)
            
            if detected.confidence >= self.confidence_threshold:
                self._ml_used += 1
                return self._to_domain_context(detected)
            
            logger.debug(
                f"ML confidence too low ({detected.confidence:.3f}), "
                "falling back to rule-based"
            )
        
        # Rule-based detection (fallback or primary)
        self._rule_based_used += 1
        detected = self._detect_rule_based(query_text, signals)
        
        return self._to_domain_context(detected)
    
    def _extract_signals(
        self,
        query_text: str,
        metadata: Optional[Dict[str, Any]],
    ) -> Dict[str, float]:
        """
        Extract signals for domain detection.
        
        Returns dictionary of signal_name -> strength (0-1)
        """
        signals: Dict[str, float] = {}
        query_lower = query_text.lower()
        
        # Text-based signals
        for domain, patterns in DOMAIN_PATTERNS.items():
            keyword_matches = sum(
                1 for kw in patterns["keywords"]
                if kw in query_lower
            )
            if keyword_matches > 0:
                signal_strength = min(keyword_matches / 3.0, 1.0)
                signals[f"text_{domain.value}"] = signal_strength
        
        # Metadata-based signals
        if metadata:
            for domain, patterns in DOMAIN_PATTERNS.items():
                indicator_matches = sum(
                    1 for ind in patterns["indicators"]
                    if ind in metadata
                )
                if indicator_matches > 0:
                    signal_strength = min(indicator_matches / 2.0, 1.0)
                    signals[f"meta_{domain.value}"] = signal_strength
        
        return signals
    
    def _detect_rule_based(
        self,
        query_text: str,
        signals: Dict[str, float],
    ) -> DetectedDomain:
        """
        Rule-based domain detection using pattern matching.
        
        Fast and deterministic, good for common cases.
        """
        # Aggregate signals by domain
        domain_scores: Dict[DomainType, float] = {}
        
        for signal_name, strength in signals.items():
            for domain in DomainType:
                if domain.value in signal_name:
                    domain_scores[domain] = (
                        domain_scores.get(domain, 0.0) + strength
                    )
        
        # Normalize scores
        max_score = max(domain_scores.values()) if domain_scores else 0.0
        if max_score > 0:
            for domain in domain_scores:
                domain_scores[domain] /= max_score
        
        # Get top domain
        if domain_scores:
            sorted_domains = sorted(
                domain_scores.items(),
                key=lambda x: x[1],
                reverse=True
            )
            top_domain, confidence = sorted_domains[0]
            
            # Get alternatives
            alternatives = [
                (domain, score)
                for domain, score in sorted_domains[1:4]
                if score > 0.3
            ]
        else:
            # No match, default to generic API
            top_domain = DomainType.GENERIC_API
            confidence = 0.5
            alternatives = []
        
        # Determine confidence level
        confidence_level = self._get_confidence_level(confidence)
        
        return DetectedDomain(
            domain_type=top_domain,
            confidence=confidence,
            confidence_level=confidence_level,
            signals=signals,
            method="rule_based",
            alternatives=alternatives,
            metadata={
                "domain_scores": {
                    domain.value: score
                    for domain, score in domain_scores.items()
                },
            },
        )
    
    async def _detect_ml(
        self,
        query_text: str,
        signals: Dict[str, float],
    ) -> DetectedDomain:
        """
        ML-based domain detection using BERT classifier (ONNX).
        
        High accuracy with fast inference (<10ms target).
        Falls back to rule-based if unavailable.
        """
        # Check ML availability
        if not ML_AVAILABLE:
            logger.debug("ML not available, using rule-based")
            return self._detect_rule_based(query_text, signals)
        
        # Load model if needed
        if self._model is None:
            try:
                self._model = get_domain_classifier(self.model_path)
                if self._model is None:
                    logger.warning("ML model not found, using rule-based")
                    self._ml_enabled = False
                    return self._detect_rule_based(query_text, signals)
                else:
                    self._ml_enabled = True
                    logger.info("✅ ML domain classifier loaded")
            except Exception as e:
                logger.error(f"Failed to load ML model: {e}")
                self._ml_enabled = False
                return self._detect_rule_based(query_text, signals)
        
        # ML prediction
        try:
            prediction = self._model.predict(query_text)
            
            # Map to DomainType
            domain_mapping = {
                "ecommerce": DomainType.ECOMMERCE,
                "procurement": DomainType.PUBLIC_PROCUREMENT,
                "lead_generation": DomainType.LEAD_GENERATION,
                "travel": DomainType.TRAVEL,
                "real_estate": DomainType.REAL_ESTATE,
                "jobs": DomainType.JOBS,
            }
            
            detected_domain = domain_mapping.get(
                prediction.domain,
                self.default_domain
            )
            
            # Build alternatives from probabilities
            alternatives = [
                (domain_mapping.get(domain, self.default_domain), prob)
                for domain, prob in prediction.all_probabilities.items()
                if domain != prediction.domain and prob > 0.1
            ]
            alternatives.sort(key=lambda x: x[1], reverse=True)
            
            logger.info(
                f"ML detection: {detected_domain.value} "
                f"(confidence: {prediction.confidence:.3f}, "
                f"latency: {prediction.latency_ms:.2f}ms)"
            )
            
            return DetectedDomain(
                domain_type=detected_domain,
                confidence=prediction.confidence,
                confidence_level=self._get_confidence_level(prediction.confidence),
                method="ml_bert",
                signals={"ml_latency_ms": prediction.latency_ms},
                alternatives=alternatives[:2],  # Top 2 alternatives
                metadata={
                    "ml_probabilities": prediction.all_probabilities,
                    "ml_latency_ms": prediction.latency_ms,
                }
            )
            
        except Exception as e:
            logger.error(f"ML prediction failed: {e}, using rule-based")
            return self._detect_rule_based(query_text, signals)
    
    async def _is_model_available(self) -> bool:
        """Check if ML model is available and loaded."""
        if not ML_AVAILABLE:
            return False
        
        if not self.model_path:
            # Try default path
            default_path = Path("models/domain_classifier/model.onnx")
            if default_path.exists():
                self.model_path = default_path
            else:
                return False
        
        if self._model is None:
            # Try to load
            try:
                self._model = get_domain_classifier(self.model_path)
                self._ml_enabled = self._model is not None
                return self._ml_enabled
            except Exception as e:
                logger.error(f"Failed to load model: {e}")
                return False
        
        return self._ml_enabled
    
    def _to_domain_context(self, detected: DetectedDomain) -> DomainContext:
        """Convert DetectedDomain to DomainContext."""
        return DomainContext(
            domain_type=detected.domain_type,
            confidence=detected.confidence,
            confidence_level=detected.confidence_level,
            metadata=detected.metadata,
            detection_method=detected.method,
            alternative_domains=detected.alternatives,
        )
    
    @staticmethod
    def _get_confidence_level(confidence: float) -> ConfidenceLevel:
        """Convert confidence score to level."""
        if confidence >= 0.9:
            return ConfidenceLevel.VERY_HIGH
        elif confidence >= 0.75:
            return ConfidenceLevel.HIGH
        elif confidence >= 0.5:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def get_stats(self) -> Dict[str, Any]:
        """Get detector statistics."""
        ml_ratio = (
            self._ml_used / self._total_detections
            if self._total_detections > 0
            else 0.0
        )
        
        return {
            "total_detections": self._total_detections,
            "ml_used": self._ml_used,
            "rule_based_used": self._rule_based_used,
            "ml_usage_ratio": round(ml_ratio, 3),
        }


__all__ = ["DomainDetector"]

