"""
Core Testing Module for Gift Genie.

Provides advanced testing capabilities including:
- Dredd integration (OpenAPI doc-parity testing)
- Schemathesis integration (property-based API testing)
- JUnit XML export (CI/CD integration)
- Prometheus metrics export
"""

from .test_runner import (
    TestRunner,
    TestResult,
    TestSuite,
    TestStatus,
    run_dredd_tests,
    run_schemathesis_tests,
)

__all__ = [
    "TestRunner",
    "TestResult",
    "TestSuite",
    "TestStatus",
    "run_dredd_tests",
    "run_schemathesis_tests",
]

