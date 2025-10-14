"""
Smart Defaults - Phase 3.2.

Intelligent auto-configuration based on API characteristics:
1. Auto-select best embedding model per API domain
2. Auto-tune consensus weights based on API maturity
3. Auto-generate test cases from OpenAPI examples

Production-ready with domain-specific intelligence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)


class APIDomain(str, Enum):
    """API domain categories."""
    ECOMMERCE = "ecommerce"
    PAYMENTS = "payments"
    SOCIAL = "social"
    DEVELOPER_TOOLS = "developer_tools"
    COMMUNICATION = "communication"
    PRODUCTIVITY = "productivity"
    ANALYTICS = "analytics"
    GENERIC = "generic"


class APIMaturity(str, Enum):
    """API maturity levels."""
    STABLE = "stable"  # Well-documented, versioned, rarely changes
    MATURE = "mature"  # Good docs, some changes
    EVOLVING = "evolving"  # Frequent changes
    EXPERIMENTAL = "experimental"  # Unstable, preview


@dataclass
class EmbeddingModelConfig:
    """Embedding model configuration."""
    model_name: str
    embedding_dim: int
    max_tokens: int
    specialization: str
    recommended_for: List[APIDomain] = field(default_factory=list)


@dataclass
class ConsensusWeightsConfig:
    """Consensus weights configuration."""
    weight_deterministic: float
    weight_neural: float
    weight_llm: float
    threshold_accept: float
    threshold_abstain: float
    rationale: str


@dataclass
class TestCase:
    """Auto-generated test case."""
    name: str
    description: str
    method: str
    endpoint: str
    request_data: Optional[Dict[str, Any]] = None
    expected_status: int = 200
    expected_schema: Optional[Dict[str, Any]] = None


class DomainClassifier:
    """Classify API into domain categories."""

    # Domain keywords for classification
    DOMAIN_KEYWORDS = {
        APIDomain.ECOMMERCE: [
            "product", "cart", "order", "checkout", "shop", "store",
            "inventory", "catalog", "customer", "payment", "shipping"
        ],
        APIDomain.PAYMENTS: [
            "payment", "charge", "invoice", "subscription", "billing",
            "transaction", "refund", "card", "account", "balance"
        ],
        APIDomain.SOCIAL: [
            "user", "profile", "post", "comment", "like", "follow",
            "friend", "message", "notification", "feed"
        ],
        APIDomain.DEVELOPER_TOOLS: [
            "repository", "commit", "issue", "pull", "branch", "deploy",
            "build", "test", "ci", "cd", "pipeline"
        ],
        APIDomain.COMMUNICATION: [
            "email", "sms", "call", "chat", "message", "channel",
            "conversation", "thread", "attachment"
        ],
        APIDomain.PRODUCTIVITY: [
            "task", "project", "calendar", "event", "document", "note",
            "reminder", "team", "workspace", "board"
        ],
        APIDomain.ANALYTICS: [
            "metric", "event", "tracking", "analytics", "report",
            "dashboard", "chart", "stat", "insight"
        ],
    }

    def classify(self, openapi_spec: Dict[str, Any], api_name: str = "") -> APIDomain:
        """
        Classify API into domain category.

        Args:
            openapi_spec: OpenAPI specification
            api_name: Optional API name for hint

        Returns:
            Detected APIDomain
        """
        # Direct mapping for known APIs
        KNOWN_APIS = {
            "shopify": APIDomain.ECOMMERCE,
            "woocommerce": APIDomain.ECOMMERCE,
            "magento": APIDomain.ECOMMERCE,
            "stripe": APIDomain.PAYMENTS,
            "paypal": APIDomain.PAYMENTS,
            "square": APIDomain.PAYMENTS,
            "github": APIDomain.DEVELOPER_TOOLS,
            "gitlab": APIDomain.DEVELOPER_TOOLS,
            "bitbucket": APIDomain.DEVELOPER_TOOLS,
            "facebook": APIDomain.SOCIAL,
            "twitter": APIDomain.SOCIAL,
            "instagram": APIDomain.SOCIAL,
            "twilio": APIDomain.COMMUNICATION,
            "sendgrid": APIDomain.COMMUNICATION,
            "slack": APIDomain.COMMUNICATION,
            "google-analytics": APIDomain.ANALYTICS,
            "mixpanel": APIDomain.ANALYTICS,
        }

        api_lower = api_name.lower()
        if api_lower in KNOWN_APIS:
            return KNOWN_APIS[api_lower]

        # Score each domain based on keyword matches
        domain_scores = {domain: 0 for domain in APIDomain}

        # Analyze paths
        paths = openapi_spec.get("paths", {})
        all_text = ""

        # Collect text from paths, operations, descriptions
        for path, methods in paths.items():
            all_text += path.lower() + " "

            for method, details in methods.items():
                if isinstance(details, dict):
                    all_text += details.get("summary", "").lower() + " "
                    all_text += details.get("description", "").lower() + " "
                    all_text += details.get("operationId", "").lower() + " "

        # Collect text from tags
        tags = openapi_spec.get("tags", [])
        for tag in tags:
            all_text += tag.get("name", "").lower() + " "
            all_text += tag.get("description", "").lower() + " "

        # Score domains
        for domain, keywords in self.DOMAIN_KEYWORDS.items():
            for keyword in keywords:
                # Count occurrences
                count = all_text.count(keyword)
                domain_scores[domain] += count

        # Get domain with highest score
        if max(domain_scores.values()) > 0:
            best_domain = max(domain_scores, key=domain_scores.get)
            logger.info(f"Classified as {best_domain.value} (score: {domain_scores[best_domain]})")
            return best_domain

        # Default to generic
        logger.info("Could not classify domain - using GENERIC")
        return APIDomain.GENERIC


class MaturityAssessor:
    """Assess API maturity level."""

    def assess(self, openapi_spec: Dict[str, Any]) -> APIMaturity:
        """
        Assess API maturity from OpenAPI spec.

        Args:
            openapi_spec: OpenAPI specification

        Returns:
            Detected APIMaturity
        """
        score = 0
        max_score = 10

        # Check for version (2 points)
        version = openapi_spec.get("info", {}).get("version", "")
        if version:
            # Semantic versioning suggests stability
            if version.startswith(("1.", "2.", "3.", "4.", "5.")):
                score += 2
                logger.debug("Has stable version number")
            elif "beta" in version.lower() or "alpha" in version.lower():
                score += 0.5
                logger.debug("Has beta/alpha version")
            else:
                score += 1

        # Check for comprehensive documentation (2 points)
        has_descriptions = False
        paths = openapi_spec.get("paths", {})

        desc_count = 0
        total_operations = 0

        for path, methods in paths.items():
            for method, details in methods.items():
                if method.lower() in ["get", "post", "put", "delete", "patch"]:
                    total_operations += 1
                    if isinstance(details, dict):
                        if details.get("description") or details.get("summary"):
                            desc_count += 1

        if total_operations > 0:
            doc_ratio = desc_count / total_operations
            if doc_ratio > 0.8:
                score += 2
                has_descriptions = True
                logger.debug(f"High documentation ratio: {doc_ratio:.2f}")
            elif doc_ratio > 0.5:
                score += 1

        # Check for schemas (2 points)
        components = openapi_spec.get("components", {})
        schemas = components.get("schemas", {})

        if len(schemas) > 10:
            score += 2
            logger.debug(f"Rich schema definitions: {len(schemas)}")
        elif len(schemas) > 5:
            score += 1

        # Check for examples (2 points)
        example_count = 0

        for path, methods in paths.items():
            for method, details in methods.items():
                if isinstance(details, dict):
                    # Check for examples in responses
                    responses = details.get("responses", {})
                    for status, response in responses.items():
                        if isinstance(response, dict):
                            content = response.get("content", {})
                            for media_type, media_content in content.items():
                                if "example" in media_content or "examples" in media_content:
                                    example_count += 1

        if example_count > 10:
            score += 2
            logger.debug(f"Many examples: {example_count}")
        elif example_count > 3:
            score += 1

        # Check for security schemes (2 points)
        security_schemes = components.get("securitySchemes", {})
        if len(security_schemes) > 0:
            score += 2
            logger.debug(f"Security schemes defined: {len(security_schemes)}")

        # Determine maturity
        if score >= 8:
            return APIMaturity.STABLE
        elif score >= 6:
            return APIMaturity.MATURE
        elif score >= 3:
            return APIMaturity.EVOLVING
        else:
            return APIMaturity.EXPERIMENTAL


class EmbeddingModelSelector:
    """Select best embedding model for API domain."""

    # Available embedding models
    MODELS = {
        "all-MiniLM-L6-v2": EmbeddingModelConfig(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            embedding_dim=384,
            max_tokens=256,
            specialization="General-purpose, fast, good balance",
            recommended_for=[APIDomain.GENERIC]
        ),
        "all-mpnet-base-v2": EmbeddingModelConfig(
            model_name="sentence-transformers/all-mpnet-base-v2",
            embedding_dim=768,
            max_tokens=384,
            specialization="High quality, semantic understanding",
            recommended_for=[APIDomain.ECOMMERCE, APIDomain.PRODUCTIVITY]
        ),
        "multi-qa-MiniLM-L6-cos-v1": EmbeddingModelConfig(
            model_name="sentence-transformers/multi-qa-MiniLM-L6-cos-v1",
            embedding_dim=384,
            max_tokens=512,
            specialization="Question-answering optimized",
            recommended_for=[APIDomain.COMMUNICATION, APIDomain.SOCIAL]
        ),
        "paraphrase-MiniLM-L6-v2": EmbeddingModelConfig(
            model_name="sentence-transformers/paraphrase-MiniLM-L6-v2",
            embedding_dim=384,
            max_tokens=128,
            specialization="Paraphrase detection, semantic similarity",
            recommended_for=[APIDomain.DEVELOPER_TOOLS, APIDomain.ANALYTICS]
        ),
    }

    def select(self, domain: APIDomain, prioritize_speed: bool = False) -> EmbeddingModelConfig:
        """
        Select best embedding model for domain.

        Args:
            domain: API domain
            prioritize_speed: If True, prefer faster models

        Returns:
            Selected EmbeddingModelConfig
        """
        # Check for domain-specific recommendations
        for model_config in self.MODELS.values():
            if domain in model_config.recommended_for:
                logger.info(f"Selected {model_config.model_name} for {domain.value}")
                return model_config

        # Fallback: choose based on speed priority
        if prioritize_speed:
            # Smaller models are faster
            model = self.MODELS["all-MiniLM-L6-v2"]
            logger.info(f"Selected fast model: {model.model_name}")
            return model
        else:
            # Higher quality model
            model = self.MODELS["all-mpnet-base-v2"]
            logger.info(f"Selected quality model: {model.model_name}")
            return model


class ConsensusWeightsTuner:
    """Auto-tune consensus weights based on API characteristics."""

    def tune(self, domain: APIDomain, maturity: APIMaturity) -> ConsensusWeightsConfig:
        """
        Tune consensus weights for API characteristics.

        Args:
            domain: API domain
            maturity: API maturity level

        Returns:
            Optimized ConsensusWeightsConfig
        """
        # Base weights (default)
        w_det = 0.6
        w_neural = 0.3
        w_llm = 0.1
        threshold_accept = 0.85
        threshold_abstain = 0.70

        # Adjust based on maturity
        if maturity == APIMaturity.STABLE:
            # Stable APIs: trust deterministic rules more
            w_det = 0.7
            w_neural = 0.25
            w_llm = 0.05
            threshold_accept = 0.90  # Higher bar for acceptance
            rationale = "Stable API: High trust in deterministic rules"

        elif maturity == APIMaturity.MATURE:
            # Mature APIs: balanced approach
            w_det = 0.6
            w_neural = 0.3
            w_llm = 0.1
            threshold_accept = 0.85
            rationale = "Mature API: Balanced consensus approach"

        elif maturity == APIMaturity.EVOLVING:
            # Evolving APIs: rely more on neural + LLM
            w_det = 0.5
            w_neural = 0.35
            w_llm = 0.15
            threshold_accept = 0.80  # Lower bar due to uncertainty
            rationale = "Evolving API: Higher reliance on ML/LLM due to changes"

        else:  # EXPERIMENTAL
            # Experimental APIs: heavy LLM reliance
            w_det = 0.4
            w_neural = 0.35
            w_llm = 0.25
            threshold_accept = 0.75
            threshold_abstain = 0.65
            rationale = "Experimental API: High LLM weight for ambiguity handling"

        # Domain-specific adjustments
        if domain == APIDomain.PAYMENTS:
            # Financial data: increase accept threshold
            threshold_accept = min(0.95, threshold_accept + 0.05)
            rationale += " + Higher threshold for financial domain"

        elif domain == APIDomain.ECOMMERCE:
            # E-commerce: balanced
            pass  # Use defaults

        elif domain == APIDomain.DEVELOPER_TOOLS:
            # Developer tools: trust deterministic more (clear naming)
            w_det = min(0.75, w_det + 0.05)
            w_neural = max(0.20, w_neural - 0.03)
            w_llm = max(0.05, w_llm - 0.02)
            rationale += " + Higher deterministic weight for clear naming conventions"

        logger.info(f"Tuned weights for {domain.value}/{maturity.value}: det={w_det}, neural={w_neural}, llm={w_llm}")

        return ConsensusWeightsConfig(
            weight_deterministic=w_det,
            weight_neural=w_neural,
            weight_llm=w_llm,
            threshold_accept=threshold_accept,
            threshold_abstain=threshold_abstain,
            rationale=rationale
        )


class TestCaseGenerator:
    """Auto-generate test cases from OpenAPI examples."""

    def generate(
        self,
        openapi_spec: Dict[str, Any],
        max_tests: int = 10
    ) -> List[TestCase]:
        """
        Generate test cases from OpenAPI spec.

        Args:
            openapi_spec: OpenAPI specification
            max_tests: Maximum number of test cases

        Returns:
            List of generated test cases
        """
        tests = []
        paths = openapi_spec.get("paths", {})

        for path, methods in list(paths.items())[:max_tests]:
            for method in ["get", "post", "put", "delete", "patch"]:
                if method not in methods:
                    continue

                method_details = methods[method]
                operation_id = method_details.get("operationId", f"{method}_{path.replace('/', '_')}")

                # Generate test name
                test_name = f"test_{operation_id}"
                description = method_details.get("summary", method_details.get("description", f"Test {method.upper()} {path}"))

                # Extract expected status
                responses = method_details.get("responses", {})
                expected_status = 200  # Default

                # Find success status
                for status_code in ["200", "201", "204"]:
                    if status_code in responses:
                        expected_status = int(status_code)
                        break

                # Extract request data from examples
                request_data = None
                if method in ["post", "put", "patch"]:
                    request_body = method_details.get("requestBody", {})
                    content = request_body.get("content", {})

                    if "application/json" in content:
                        schema = content["application/json"].get("schema", {})
                        if "example" in schema:
                            request_data = schema["example"]
                        elif "examples" in schema:
                            # Take first example
                            examples = schema["examples"]
                            if examples:
                                first_example_key = list(examples.keys())[0]
                                request_data = examples[first_example_key].get("value")

                # Extract expected schema
                expected_schema = None
                if str(expected_status) in responses:
                    response_details = responses[str(expected_status)]
                    content = response_details.get("content", {})

                    if "application/json" in content:
                        expected_schema = content["application/json"].get("schema")

                tests.append(TestCase(
                    name=test_name,
                    description=description,
                    method=method.upper(),
                    endpoint=path,
                    request_data=request_data,
                    expected_status=expected_status,
                    expected_schema=expected_schema
                ))

                if len(tests) >= max_tests:
                    return tests

        logger.info(f"Generated {len(tests)} test cases from OpenAPI spec")
        return tests


__all__ = [
    "APIDomain",
    "APIMaturity",
    "EmbeddingModelConfig",
    "ConsensusWeightsConfig",
    "TestCase",
    "DomainClassifier",
    "MaturityAssessor",
    "EmbeddingModelSelector",
    "ConsensusWeightsTuner",
    "TestCaseGenerator",
]
