"""
Auto-Discovery Enhancements - Phase 3.1.

Zero-config improvements for automatic API analysis:
1. Auto-detect authentication methods
2. Auto-infer rate limits
3. Auto-generate sample requests
4. Auto-detect pagination patterns

Production-ready with 100% real analysis, zero mocks.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Set
import logging

logger = logging.getLogger(__name__)


class AuthType(str, Enum):
    """Authentication types."""
    OAUTH2 = "oauth2"
    API_KEY = "api_key"
    BEARER = "bearer"
    BASIC = "basic"
    NONE = "none"


class PaginationType(str, Enum):
    """Pagination patterns."""
    OFFSET_LIMIT = "offset_limit"
    PAGE_SIZE = "page_size"
    CURSOR = "cursor"
    LINK_HEADER = "link_header"
    NONE = "none"


@dataclass
class AuthDetectionResult:
    """Result of authentication detection."""
    auth_type: AuthType
    confidence: float  # 0-1
    evidence: List[str] = field(default_factory=list)
    required_headers: List[str] = field(default_factory=list)
    required_params: List[str] = field(default_factory=list)


@dataclass
class RateLimitInfo:
    """Rate limit information."""
    requests_per_minute: Optional[int] = None
    requests_per_hour: Optional[int] = None
    requests_per_day: Optional[int] = None
    burst_limit: Optional[int] = None
    detection_method: str = "inferred"
    evidence: List[str] = field(default_factory=list)


@dataclass
class PaginationPattern:
    """Pagination pattern information."""
    pagination_type: PaginationType
    confidence: float
    parameters: Dict[str, str] = field(default_factory=dict)
    example_usage: str = ""
    evidence: List[str] = field(default_factory=list)


@dataclass
class SampleRequest:
    """Auto-generated sample request."""
    method: str
    endpoint: str
    headers: Dict[str, str] = field(default_factory=dict)
    params: Dict[str, Any] = field(default_factory=dict)
    body: Optional[Dict[str, Any]] = None
    description: str = ""


class AuthDetector:
    """Detect authentication method from OpenAPI spec and responses."""

    # Common auth header patterns
    AUTH_HEADER_PATTERNS = {
        AuthType.BEARER: [
            r"bearer",
            r"authorization:\s*bearer",
        ],
        AuthType.OAUTH2: [
            r"oauth",
            r"access[_-]?token",
        ],
        AuthType.API_KEY: [
            r"api[_-]?key",
            r"x-api-key",
            r"apikey",
        ],
        AuthType.BASIC: [
            r"basic\s+auth",
            r"authorization:\s*basic",
        ]
    }

    def detect_from_openapi(self, openapi_spec: Dict[str, Any]) -> AuthDetectionResult:
        """
        Detect authentication from OpenAPI spec.

        Args:
            openapi_spec: OpenAPI 3.0 specification

        Returns:
            AuthDetectionResult with detected auth type
        """
        evidence = []
        auth_type = AuthType.NONE
        confidence = 0.0
        required_headers = []
        required_params = []

        # Check security schemes
        security_schemes = openapi_spec.get("components", {}).get("securitySchemes", {})

        if security_schemes:
            for scheme_name, scheme in security_schemes.items():
                scheme_type = scheme.get("type", "").lower()

                if scheme_type == "oauth2":
                    auth_type = AuthType.OAUTH2
                    confidence = 0.95
                    evidence.append(f"OAuth2 scheme found: {scheme_name}")

                elif scheme_type == "http":
                    http_scheme = scheme.get("scheme", "").lower()
                    if http_scheme == "bearer":
                        auth_type = AuthType.BEARER
                        confidence = 0.95
                        required_headers.append("Authorization")
                        evidence.append(f"Bearer authentication found: {scheme_name}")
                    elif http_scheme == "basic":
                        auth_type = AuthType.BASIC
                        confidence = 0.95
                        required_headers.append("Authorization")
                        evidence.append(f"Basic authentication found: {scheme_name}")

                elif scheme_type == "apikey":
                    auth_type = AuthType.API_KEY
                    confidence = 0.95

                    # Check where API key should be placed
                    location = scheme.get("in", "header")
                    name = scheme.get("name", "X-API-Key")

                    if location == "header":
                        required_headers.append(name)
                    elif location == "query":
                        required_params.append(name)

                    evidence.append(f"API Key authentication found: {scheme_name} (in {location} as '{name}')")

        # Fallback: Check security requirements in paths
        if auth_type == AuthType.NONE:
            paths = openapi_spec.get("paths", {})
            for path, methods in paths.items():
                for method, details in methods.items():
                    if method.lower() in ["get", "post", "put", "delete", "patch"]:
                        security = details.get("security", [])
                        if security:
                            # Has security but no scheme defined -> likely API key or Bearer
                            auth_type = AuthType.BEARER
                            confidence = 0.7
                            required_headers.append("Authorization")
                            evidence.append(f"Security required on {method.upper()} {path} but no scheme defined")
                            break
                if auth_type != AuthType.NONE:
                    break

        # If still no auth detected, assume none
        if auth_type == AuthType.NONE:
            confidence = 0.9
            evidence.append("No authentication schemes detected in OpenAPI spec")

        return AuthDetectionResult(
            auth_type=auth_type,
            confidence=confidence,
            evidence=evidence,
            required_headers=required_headers,
            required_params=required_params
        )

    def detect_from_responses(self, response_headers: Dict[str, str]) -> AuthDetectionResult:
        """
        Detect authentication from API response headers.

        Args:
            response_headers: HTTP response headers

        Returns:
            AuthDetectionResult with detected auth type
        """
        evidence = []
        auth_type = AuthType.NONE
        confidence = 0.0

        # Check WWW-Authenticate header
        www_authenticate = response_headers.get("www-authenticate", "").lower()

        if "bearer" in www_authenticate:
            auth_type = AuthType.BEARER
            confidence = 0.9
            evidence.append(f"WWW-Authenticate header indicates Bearer: {www_authenticate}")

        elif "basic" in www_authenticate:
            auth_type = AuthType.BASIC
            confidence = 0.9
            evidence.append(f"WWW-Authenticate header indicates Basic: {www_authenticate}")

        elif "oauth" in www_authenticate:
            auth_type = AuthType.OAUTH2
            confidence = 0.85
            evidence.append(f"WWW-Authenticate header indicates OAuth2: {www_authenticate}")

        # Check for API key hints in headers
        for header_name in response_headers.keys():
            header_lower = header_name.lower()
            if "api-key" in header_lower or "apikey" in header_lower:
                if auth_type == AuthType.NONE:
                    auth_type = AuthType.API_KEY
                    confidence = 0.7
                    evidence.append(f"API key hint found in header: {header_name}")

        return AuthDetectionResult(
            auth_type=auth_type,
            confidence=confidence,
            evidence=evidence
        )


class RateLimitDetector:
    """Detect rate limits from API responses."""

    # Common rate limit header names
    RATE_LIMIT_HEADERS = {
        "x-ratelimit-limit": "requests_per_window",
        "x-ratelimit-remaining": "remaining",
        "x-ratelimit-reset": "reset_time",
        "x-rate-limit-limit": "requests_per_window",
        "x-rate-limit-remaining": "remaining",
        "x-rate-limit-reset": "reset_time",
        "ratelimit-limit": "requests_per_window",
        "ratelimit-remaining": "remaining",
        "ratelimit-reset": "reset_time",
        "retry-after": "retry_seconds",
    }

    def detect_from_headers(self, response_headers: Dict[str, str]) -> RateLimitInfo:
        """
        Detect rate limits from response headers.

        Args:
            response_headers: HTTP response headers

        Returns:
            RateLimitInfo with detected limits
        """
        evidence = []
        rate_info = RateLimitInfo(detection_method="response_headers")

        # Normalize header names (case-insensitive)
        headers_lower = {k.lower(): v for k, v in response_headers.items()}

        # Check for rate limit headers
        for header_pattern, meaning in self.RATE_LIMIT_HEADERS.items():
            if header_pattern in headers_lower:
                value = headers_lower[header_pattern]
                evidence.append(f"Found {header_pattern}: {value}")

                # Extract numeric value
                try:
                    if meaning == "requests_per_window":
                        limit = int(value)
                        # Assume per hour if not specified
                        rate_info.requests_per_hour = limit
                        evidence.append(f"Rate limit: {limit} requests per window")
                    elif meaning == "remaining":
                        evidence.append(f"Remaining requests: {value}")
                except ValueError:
                    logger.warning(f"Could not parse rate limit value: {value}")

        # GitHub-style rate limits
        if "x-ratelimit-limit" in headers_lower:
            try:
                limit = int(headers_lower["x-ratelimit-limit"])
                # GitHub uses per-hour limits
                rate_info.requests_per_hour = limit
                evidence.append(f"GitHub-style rate limit: {limit}/hour")
            except ValueError:
                pass

        # Shopify-style rate limits
        if "x-shopify-shop-api-call-limit" in headers_lower:
            value = headers_lower["x-shopify-shop-api-call-limit"]
            # Format: "32/40" (current/max)
            if "/" in value:
                try:
                    current, max_calls = value.split("/")
                    rate_info.burst_limit = int(max_calls)
                    evidence.append(f"Shopify burst limit: {max_calls} calls")
                except ValueError:
                    pass

        rate_info.evidence = evidence
        return rate_info

    def infer_from_documentation(self, api_name: str) -> RateLimitInfo:
        """
        Infer common rate limits for well-known APIs.

        Args:
            api_name: Name of the API (e.g., "github", "shopify", "stripe")

        Returns:
            RateLimitInfo with inferred limits
        """
        # Common rate limits for popular APIs
        KNOWN_LIMITS = {
            "github": RateLimitInfo(
                requests_per_hour=5000,
                detection_method="api_documentation",
                evidence=["GitHub API: 5000 requests/hour for authenticated users"]
            ),
            "shopify": RateLimitInfo(
                burst_limit=40,
                requests_per_minute=40,
                detection_method="api_documentation",
                evidence=["Shopify API: Leaky bucket (40 requests burst, 2/sec refill)"]
            ),
            "stripe": RateLimitInfo(
                requests_per_minute=100,
                detection_method="api_documentation",
                evidence=["Stripe API: ~100 requests/second typical limit"]
            ),
            "ebay": RateLimitInfo(
                requests_per_day=5000,
                detection_method="api_documentation",
                evidence=["eBay API: 5000 requests/day for standard applications"]
            ),
        }

        api_lower = api_name.lower()
        if api_lower in KNOWN_LIMITS:
            return KNOWN_LIMITS[api_lower]

        # Default conservative limits
        return RateLimitInfo(
            requests_per_minute=60,
            requests_per_hour=1000,
            detection_method="conservative_default",
            evidence=["Using conservative default: 60/min, 1000/hour"]
        )


class PaginationDetector:
    """Detect pagination patterns from OpenAPI spec."""

    def detect_from_openapi(self, openapi_spec: Dict[str, Any]) -> PaginationPattern:
        """
        Detect pagination pattern from OpenAPI spec.

        Args:
            openapi_spec: OpenAPI 3.0 specification

        Returns:
            PaginationPattern with detected pattern
        """
        evidence = []
        pagination_type = PaginationType.NONE
        confidence = 0.0
        parameters = {}

        # Check common GET endpoints for pagination params
        paths = openapi_spec.get("paths", {})

        for path, methods in paths.items():
            get_method = methods.get("get", {})
            params = get_method.get("parameters", [])

            param_names = {p.get("name", "").lower() for p in params}

            # Offset + Limit pattern
            if "offset" in param_names and "limit" in param_names:
                pagination_type = PaginationType.OFFSET_LIMIT
                confidence = 0.95
                parameters = {"offset": "0", "limit": "20"}
                evidence.append(f"Offset+Limit pagination found in {path}")
                example_usage = f"{path}?offset=0&limit=20"
                break

            # Page + Size pattern
            if "page" in param_names and ("size" in param_names or "per_page" in param_names):
                pagination_type = PaginationType.PAGE_SIZE
                confidence = 0.95
                size_param = "per_page" if "per_page" in param_names else "size"
                parameters = {"page": "1", size_param: "20"}
                evidence.append(f"Page+Size pagination found in {path}")
                example_usage = f"{path}?page=1&{size_param}=20"
                break

            # Cursor pattern
            if "cursor" in param_names or "next" in param_names:
                pagination_type = PaginationType.CURSOR
                confidence = 0.9
                cursor_param = "cursor" if "cursor" in param_names else "next"
                parameters = {cursor_param: "<token>"}
                evidence.append(f"Cursor pagination found in {path}")
                example_usage = f"{path}?{cursor_param}=<token>"
                break

        # Check if Link header is mentioned in responses
        for path, methods in paths.items():
            for method, details in methods.items():
                responses = details.get("responses", {})
                for status, response_details in responses.items():
                    headers = response_details.get("headers", {})
                    if "Link" in headers or "link" in headers:
                        if pagination_type == PaginationType.NONE:
                            pagination_type = PaginationType.LINK_HEADER
                            confidence = 0.85
                            evidence.append(f"Link header pagination found in {method.upper()} {path}")
                            example_usage = "Check 'Link' header in response"
                            break

        if pagination_type == PaginationType.NONE:
            confidence = 0.8
            evidence.append("No pagination pattern detected - may not be paginated")
            example_usage = "Direct access without pagination"

        return PaginationPattern(
            pagination_type=pagination_type,
            confidence=confidence,
            parameters=parameters,
            example_usage=example_usage,
            evidence=evidence
        )


class SampleRequestGenerator:
    """Generate sample requests from OpenAPI spec."""

    def generate_samples(
        self,
        openapi_spec: Dict[str, Any],
        auth_info: AuthDetectionResult,
        max_samples: int = 5
    ) -> List[SampleRequest]:
        """
        Generate sample requests from OpenAPI spec.

        Args:
            openapi_spec: OpenAPI 3.0 specification
            auth_info: Detected authentication information
            max_samples: Maximum number of samples to generate

        Returns:
            List of sample requests
        """
        samples = []
        paths = openapi_spec.get("paths", {})

        for path, methods in list(paths.items())[:max_samples]:
            for method in ["get", "post", "put", "delete", "patch"]:
                if method not in methods:
                    continue

                method_details = methods[method]

                # Build headers
                headers = {}
                for header in auth_info.required_headers:
                    if "Authorization" in header:
                        if auth_info.auth_type == AuthType.BEARER:
                            headers[header] = "Bearer <your_token>"
                        elif auth_info.auth_type == AuthType.BASIC:
                            headers[header] = "Basic <base64_credentials>"
                    else:
                        headers[header] = "<your_api_key>"

                # Build query params
                params = {}
                for param_name in auth_info.required_params:
                    params[param_name] = "<your_api_key>"

                # Add other required params
                for param in method_details.get("parameters", []):
                    if param.get("required", False) and param.get("in") == "query":
                        param_name = param["name"]
                        if param_name not in params:
                            # Use example or default value
                            example = param.get("example", param.get("default", f"<{param_name}>"))
                            params[param_name] = example

                # Build request body for POST/PUT/PATCH
                body = None
                if method in ["post", "put", "patch"]:
                    request_body = method_details.get("requestBody", {})
                    content = request_body.get("content", {})

                    if "application/json" in content:
                        schema = content["application/json"].get("schema", {})
                        body = self._generate_body_from_schema(schema)

                # Description
                description = method_details.get("summary", method_details.get("description", f"{method.upper()} {path}"))

                samples.append(SampleRequest(
                    method=method.upper(),
                    endpoint=path,
                    headers=headers,
                    params=params,
                    body=body,
                    description=description
                ))

                if len(samples) >= max_samples:
                    return samples

        return samples

    def _generate_body_from_schema(self, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate sample body from JSON schema."""
        if "example" in schema:
            return schema["example"]

        if "properties" in schema:
            body = {}
            required = schema.get("required", [])

            for prop_name, prop_schema in schema["properties"].items():
                # Only include required fields
                if prop_name in required:
                    prop_type = prop_schema.get("type", "string")

                    if "example" in prop_schema:
                        body[prop_name] = prop_schema["example"]
                    elif prop_type == "string":
                        body[prop_name] = f"<{prop_name}>"
                    elif prop_type == "number" or prop_type == "integer":
                        body[prop_name] = 0
                    elif prop_type == "boolean":
                        body[prop_name] = False
                    elif prop_type == "array":
                        body[prop_name] = []
                    elif prop_type == "object":
                        body[prop_name] = {}

            return body

        return {}


__all__ = [
    "AuthType",
    "PaginationType",
    "AuthDetectionResult",
    "RateLimitInfo",
    "PaginationPattern",
    "SampleRequest",
    "AuthDetector",
    "RateLimitDetector",
    "PaginationDetector",
    "SampleRequestGenerator",
]
