"""
Empirical Ontology Validator - Validate ontologies with empirical test queries.

Tests generated ontologies with real-world queries to measure:
- Precision: % of detected concepts that are correct
- Recall (Coverage): % of expected concepts that are detected
- F1-Score: Harmonic mean of precision and recall

Production-ready features:
- Load ontology from YAML files
- Run test queries with ground truth
- Calculate precision/recall/F1 metrics
- Generate comprehensive validation reports
- Support multiple platforms (GitHub, Shopify, Stripe, etc.)

Integration: Phase 2.3 (LLM Enhancement) → Phase 2.4 (Empirical Validator) → Phase 2.5 (E2E)
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)


@dataclass
class ValidationQuery:
    """
    Single test query with expected concepts (ground truth).

    Used to validate ontology quality by comparing detected concepts
    against known expected concepts.
    """
    query: str
    expected_concepts: List[str]
    description: str = ""
    category: str = ""  # e.g., "simple_match", "synonym", "exclusion"


@dataclass
class ValidationResult:
    """
    Result of validating one query.

    Contains all metrics for a single test query:
    - True Positives (TP): Correctly detected concepts
    - False Positives (FP): Detected but not expected
    - False Negatives (FN): Expected but not detected
    - Precision, Recall, F1-Score
    """
    query: str
    expected_concepts: List[str]
    detected_concepts: List[str]

    # Metrics
    true_positives: List[str]  # Correctly detected
    false_positives: List[str]  # Detected but not expected
    false_negatives: List[str]  # Expected but not detected

    precision: float  # TP / (TP + FP)
    recall: float  # TP / (TP + FN)
    f1_score: float  # 2 * (P * R) / (P + R)

    # Metadata
    description: str = ""
    category: str = ""


@dataclass
class ValidationReport:
    """
    Complete validation report for an ontology.

    Aggregates results from all test queries and provides
    overall quality metrics.
    """
    platform: str
    ontology_path: str

    # Results
    total_queries: int
    query_results: List[ValidationResult]

    # Aggregated metrics
    avg_precision: float
    avg_recall: float
    avg_f1_score: float

    # Additional metrics
    perfect_matches: int  # Queries with 100% precision & recall
    failed_matches: int  # Queries with 0% precision & recall

    # Performance
    validation_time_seconds: float

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


class EmpiricalValidator:
    """
    Validate ontologies with empirical test queries.

    Uses real-world queries with ground truth (expected concepts) to:
    1. Measure ontology quality (precision, recall, F1)
    2. Identify weaknesses (false positives/negatives)
    3. Validate improvements (before/after comparison)

    Production-ready with comprehensive metrics and reporting.
    """

    def __init__(self, ontology_dir: Path, platform: str):
        """
        Initialize validator with ontology.

        Args:
            ontology_dir: Directory containing ontology YAML files
            platform: Platform name (e.g., "github", "shopify")
        """
        self.ontology_dir = Path(ontology_dir)
        self.platform = platform.lower()

        # Lazy load runtime
        self._runtime = None

        logger.info(f"🔍 Empirical Validator initialized for {platform}")
        logger.info(f"   Ontology dir: {self.ontology_dir}")

    @property
    def runtime(self):
        """Lazy load OntologyRuntime."""
        if self._runtime is None:
            self._runtime = self._load_ontology()
        return self._runtime

    def _load_ontology(self):
        """
        Load ontology from YAML files.

        Uses existing ontology.py loader for compatibility.

        Returns:
            OntologyRuntime instance
        """
        try:
            # Import here to avoid circular dependencies
            from ..services.ontology import _load_ontology

            logger.info(f"📂 Loading ontology from {self.ontology_dir}")

            runtime = _load_ontology(
                base_dir=self.ontology_dir,
                generated_dir=None  # Not needed for validation
            )

            logger.info(f"   ✅ Loaded {len(runtime.concepts)} concepts")
            logger.info(f"   ✅ Loaded {len(runtime.concept_aliases)} aliases")

            return runtime

        except Exception as e:
            logger.error(f"❌ Failed to load ontology: {e}")
            raise

    def validate_queries(
        self,
        test_queries: List[ValidationQuery],
    ) -> ValidationReport:
        """
        Validate ontology with multiple test queries.

        Runs all test queries and aggregates metrics into a
        comprehensive validation report.

        Args:
            test_queries: List of test queries with expected concepts

        Returns:
            ValidationReport with aggregated metrics
        """
        start_time = time.time()

        logger.info(f"🧪 Starting validation with {len(test_queries)} queries")

        query_results = []

        for i, test_query in enumerate(test_queries, 1):
            logger.debug(f"   Query {i}/{len(test_queries)}: {test_query.query}")

            result = self.validate_query(test_query)
            query_results.append(result)

        # Calculate aggregated metrics
        avg_precision = sum(r.precision for r in query_results) / len(query_results)
        avg_recall = sum(r.recall for r in query_results) / len(query_results)
        avg_f1 = sum(r.f1_score for r in query_results) / len(query_results)

        # Count perfect and failed matches
        perfect_matches = sum(
            1 for r in query_results
            if r.precision == 1.0 and r.recall == 1.0
        )
        failed_matches = sum(
            1 for r in query_results
            if r.precision == 0.0 and r.recall == 0.0
        )

        elapsed = time.time() - start_time

        logger.info(f"✅ Validation complete: {elapsed:.2f}s")
        logger.info(f"   Precision: {avg_precision:.1%}")
        logger.info(f"   Recall: {avg_recall:.1%}")
        logger.info(f"   F1-Score: {avg_f1:.1%}")
        logger.info(f"   Perfect matches: {perfect_matches}/{len(test_queries)}")

        return ValidationReport(
            platform=self.platform,
            ontology_path=str(self.ontology_dir),
            total_queries=len(test_queries),
            query_results=query_results,
            avg_precision=avg_precision,
            avg_recall=avg_recall,
            avg_f1_score=avg_f1,
            perfect_matches=perfect_matches,
            failed_matches=failed_matches,
            validation_time_seconds=elapsed,
            metadata={
                "ontology_concepts": len(self.runtime.concepts),
                "ontology_aliases": len(self.runtime.concept_aliases),
            },
        )

    def validate_query(
        self,
        query: ValidationQuery,
    ) -> ValidationResult:
        """
        Validate single query against ontology.

        Detects concepts in the query and compares with expected concepts
        to calculate precision, recall, and F1-score.

        Args:
            query: Test query with expected concepts

        Returns:
            ValidationResult with metrics
        """
        # Detect concepts using ontology runtime
        detected_concepts = self.runtime.detect_concepts(query.query)

        # Normalize for comparison (lowercase, sorted)
        expected_set = set(c.lower() for c in query.expected_concepts)
        detected_set = set(c.lower() for c in detected_concepts)

        # Calculate True Positives, False Positives, False Negatives
        true_positives = list(expected_set & detected_set)
        false_positives = list(detected_set - expected_set)
        false_negatives = list(expected_set - detected_set)

        # Calculate metrics
        precision, recall, f1_score = self._calculate_metrics(
            true_positives=true_positives,
            false_positives=false_positives,
            false_negatives=false_negatives,
        )

        return ValidationResult(
            query=query.query,
            expected_concepts=query.expected_concepts,
            detected_concepts=detected_concepts,
            true_positives=true_positives,
            false_positives=false_positives,
            false_negatives=false_negatives,
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            description=query.description,
            category=query.category,
        )

    def _calculate_metrics(
        self,
        true_positives: List[str],
        false_positives: List[str],
        false_negatives: List[str],
    ) -> Tuple[float, float, float]:
        """
        Calculate precision, recall, and F1-score.

        Formulas:
        - Precision = TP / (TP + FP)
        - Recall = TP / (TP + FN)
        - F1 = 2 * (P * R) / (P + R)

        Args:
            true_positives: Correctly detected concepts
            false_positives: Detected but not expected
            false_negatives: Expected but not detected

        Returns:
            Tuple of (precision, recall, f1_score)
        """
        tp = len(true_positives)
        fp = len(false_positives)
        fn = len(false_negatives)

        # Precision: TP / (TP + FP)
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0

        # Recall: TP / (TP + FN)
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

        # F1-Score: 2 * (P * R) / (P + R)
        f1_score = (
            2 * (precision * recall) / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )

        return precision, recall, f1_score


# Predefined test queries for common platforms

GITHUB_TEST_QUERIES = [
    ValidationQuery(
        query="repository",
        expected_concepts=["repository"],
        description="Simple concept match",
        category="simple_match",
    ),
    ValidationQuery(
        query="user account",
        expected_concepts=["user"],
        description="User concept detection",
        category="simple_match",
    ),
    ValidationQuery(
        query="pull request",
        expected_concepts=["pull_request"],
        description="Multi-word concept",
        category="multi_word",
    ),
    ValidationQuery(
        query="issue tracking bug report",
        expected_concepts=["issue"],
        description="Context-based detection",
        category="context",
    ),
    ValidationQuery(
        query="repository user",
        expected_concepts=["repository", "user"],
        description="Multiple concepts",
        category="multi_concept",
    ),
    ValidationQuery(
        query="repo",  # Synonym
        expected_concepts=["repository"],
        description="Synonym detection",
        category="synonym",
    ),
    ValidationQuery(
        query="git repository codebase",  # Multiple synonyms
        expected_concepts=["repository"],
        description="Multiple synonyms for same concept",
        category="synonym",
    ),
    ValidationQuery(
        query="archived repository",  # Exclusion keyword
        expected_concepts=[],  # Should NOT detect (archived = exclusion)
        description="Exclusion keyword test",
        category="exclusion",
    ),
]

SHOPIFY_TEST_QUERIES = [
    ValidationQuery("product", ["product"], "Simple product match", "simple_match"),
    ValidationQuery("customer order", ["customer", "order"], "Multiple concepts", "multi_concept"),
    ValidationQuery("inventory stock", ["inventory"], "Inventory detection", "simple_match"),
    ValidationQuery("product catalog", ["product"], "Context detection", "context"),
]

STRIPE_TEST_QUERIES = [
    ValidationQuery("payment", ["payment"], "Simple payment match", "simple_match"),
    ValidationQuery("customer subscription", ["customer", "subscription"], "Multiple concepts", "multi_concept"),
    ValidationQuery("invoice", ["invoice"], "Invoice detection", "simple_match"),
    ValidationQuery("charge payment", ["payment"], "Synonym detection", "synonym"),
]


def get_test_queries_for_platform(platform: str) -> List[ValidationQuery]:
    """
    Get predefined test queries for a platform.

    Args:
        platform: Platform name (github, shopify, stripe)

    Returns:
        List of test queries for the platform
    """
    platform_lower = platform.lower()

    if platform_lower == "github":
        return GITHUB_TEST_QUERIES
    elif platform_lower == "shopify":
        return SHOPIFY_TEST_QUERIES
    elif platform_lower == "stripe":
        return STRIPE_TEST_QUERIES
    else:
        logger.warning(f"No predefined test queries for platform: {platform}")
        return []


__all__ = [
    "EmpiricalValidator",
    "ValidationQuery",
    "ValidationResult",
    "ValidationReport",
    "get_test_queries_for_platform",
    "GITHUB_TEST_QUERIES",
    "SHOPIFY_TEST_QUERIES",
    "STRIPE_TEST_QUERIES",
]
