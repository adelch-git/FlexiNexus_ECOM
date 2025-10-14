"""
Advanced Test Runner for API Testing.

This module provides integration with industry-standard testing tools:
- **Dredd**: OpenAPI documentation-parity testing
- **Schemathesis**: Property-based API fuzzing and testing

The test runner executes tests, collects results, and exports to multiple formats:
- JUnit XML (for CI/CD integration)
- Prometheus metrics (for monitoring)
- JSON reports (for analysis)

Usage:
    from flexinexus.core.testing import TestRunner
    
    runner = TestRunner(openapi_spec="openapi.yaml", base_url="http://localhost:8000")
    
    # Run Dredd tests (doc-parity)
    dredd_results = await runner.run_dredd()
    
    # Run Schemathesis tests (fuzzing)
    schema_results = await runner.run_schemathesis()
    
    # Export results
    runner.export_junit_xml(Path("test-results.xml"))
    runner.export_prometheus()
"""

from __future__ import annotations

import asyncio
import json
import logging
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.etree import ElementTree as ET

logger = logging.getLogger(__name__)


class TestStatus(str, Enum):
    """Test execution status."""
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class TestResult:
    """
    Result of a single test case.
    
    Attributes:
        name: Test case name
        status: Test execution status
        duration_ms: Execution time in milliseconds
        message: Optional message (error/failure details)
        stdout: Standard output
        stderr: Standard error
        timestamp: Test execution timestamp
    """
    name: str
    status: TestStatus
    duration_ms: float = field(default=0.0)
    message: Optional[str] = field(default=None)
    stdout: Optional[str] = field(default=None)
    stderr: Optional[str] = field(default=None)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Export as dictionary."""
        return {
            "name": self.name,
            "status": self.status.value,
            "duration_ms": self.duration_ms,
            "message": self.message,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class TestSuite:
    """
    Collection of test results.
    
    Attributes:
        name: Test suite name
        tests: List of test results
        total_duration_ms: Total execution time
        timestamp: Suite execution timestamp
    """
    name: str
    tests: List[TestResult] = field(default_factory=list)
    total_duration_ms: float = field(default=0.0)
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def passed_count(self) -> int:
        """Count of passed tests."""
        return sum(1 for t in self.tests if t.status == TestStatus.PASSED)
    
    @property
    def failed_count(self) -> int:
        """Count of failed tests."""
        return sum(1 for t in self.tests if t.status == TestStatus.FAILED)
    
    @property
    def skipped_count(self) -> int:
        """Count of skipped tests."""
        return sum(1 for t in self.tests if t.status == TestStatus.SKIPPED)
    
    @property
    def error_count(self) -> int:
        """Count of errored tests."""
        return sum(1 for t in self.tests if t.status == TestStatus.ERROR)
    
    @property
    def total_count(self) -> int:
        """Total test count."""
        return len(self.tests)
    
    @property
    def success_rate(self) -> float:
        """Success rate (0.0 - 1.0)."""
        return self.passed_count / self.total_count if self.total_count > 0 else 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Export as dictionary."""
        return {
            "name": self.name,
            "tests": [t.to_dict() for t in self.tests],
            "total_duration_ms": self.total_duration_ms,
            "timestamp": self.timestamp.isoformat(),
            "summary": {
                "total": self.total_count,
                "passed": self.passed_count,
                "failed": self.failed_count,
                "skipped": self.skipped_count,
                "errors": self.error_count,
                "success_rate": self.success_rate,
            }
        }


class TestRunner:
    """
    Advanced test runner with Dredd and Schemathesis integration.
    
    This runner orchestrates API testing using industry-standard tools:
    - Dredd for OpenAPI documentation-parity
    - Schemathesis for property-based fuzzing
    
    Results are exported in multiple formats for CI/CD and monitoring.
    
    Example:
        >>> runner = TestRunner(
        ...     openapi_spec="openapi.yaml",
        ...     base_url="http://localhost:8000"
        ... )
        >>> dredd_suite = await runner.run_dredd()
        >>> print(f"Success rate: {dredd_suite.success_rate:.2%}")
        Success rate: 97.50%
    """
    
    def __init__(
        self,
        openapi_spec: str | Path,
        base_url: str,
        dredd_path: str = "dredd",
        schemathesis_path: str = "schemathesis",
    ):
        """
        Initialize test runner.
        
        Args:
            openapi_spec: Path to OpenAPI spec file (YAML or JSON)
            base_url: Base URL of API to test
            dredd_path: Path to dredd executable (default: "dredd")
            schemathesis_path: Path to schemathesis executable (default: "schemathesis")
        """
        self.openapi_spec = Path(openapi_spec)
        self.base_url = base_url
        self.dredd_path = dredd_path
        self.schemathesis_path = schemathesis_path
        
        self.suites: List[TestSuite] = []
        
        if not self.openapi_spec.exists():
            raise FileNotFoundError(f"OpenAPI spec not found: {self.openapi_spec}")
        
        logger.info(f"TestRunner initialized: spec={self.openapi_spec}, url={self.base_url}")
    
    async def run_dredd(
        self,
        timeout: int = 300,
        reporter: str = "json",
        only: Optional[List[str]] = None,
    ) -> TestSuite:
        """
        Run Dredd tests for OpenAPI documentation-parity.
        
        Dredd validates that your API implementation matches the OpenAPI spec.
        
        Args:
            timeout: Maximum execution time in seconds
            reporter: Dredd reporter format (json, junit, html)
            only: Optional list of specific endpoints to test
        
        Returns:
            TestSuite with Dredd test results
        
        Example:
            >>> suite = await runner.run_dredd(timeout=60)
            >>> print(f"Passed: {suite.passed_count}/{suite.total_count}")
            Passed: 42/43
        """
        logger.info(f"Running Dredd tests: {self.openapi_spec}")
        start_time = time.time()
        
        # Check if dredd is installed
        if not self._check_dredd_installed():
            logger.error("Dredd not installed. Install with: npm install -g dredd")
            return self._create_error_suite("dredd", "Dredd not installed")
        
        # Create temp output file for JSON report
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tmp:
            output_file = Path(tmp.name)
        
        try:
            # Build dredd command
            cmd = [
                self.dredd_path,
                str(self.openapi_spec),
                self.base_url,
                f"--reporter={reporter}",
                f"--output={output_file}",
            ]
            
            if only:
                for endpoint in only:
                    cmd.extend(["--only", endpoint])
            
            # Run dredd
            logger.debug(f"Dredd command: {' '.join(cmd)}")
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                logger.error(f"Dredd timeout after {timeout}s")
                return self._create_error_suite("dredd", f"Timeout after {timeout}s")
            
            duration_ms = (time.time() - start_time) * 1000
            
            # Parse results
            suite = self._parse_dredd_results(output_file, duration_ms, stdout, stderr)
            
            self.suites.append(suite)
            logger.info(f"Dredd completed: {suite.passed_count}/{suite.total_count} passed")
            
            return suite
            
        finally:
            # Clean up temp file
            if output_file.exists():
                output_file.unlink()
    
    async def run_schemathesis(
        self,
        checks: Optional[List[str]] = None,
        max_examples: int = 100,
        timeout: int = 300,
    ) -> TestSuite:
        """
        Run Schemathesis property-based tests.
        
        Schemathesis generates test cases based on your OpenAPI spec and fuzzes
        your API with various inputs to find edge cases and bugs.
        
        Args:
            checks: List of checks to run (e.g., "not_a_server_error", "status_code_conformance")
            max_examples: Maximum number of test examples to generate per endpoint
            timeout: Maximum execution time in seconds
        
        Returns:
            TestSuite with Schemathesis test results
        
        Example:
            >>> suite = await runner.run_schemathesis(max_examples=50)
            >>> print(f"Errors found: {suite.failed_count}")
            Errors found: 0
        """
        logger.info(f"Running Schemathesis tests: {self.openapi_spec}")
        start_time = time.time()
        
        # Check if schemathesis is installed
        if not self._check_schemathesis_installed():
            logger.error("Schemathesis not installed. Install with: pip install schemathesis")
            return self._create_error_suite("schemathesis", "Schemathesis not installed")
        
        # Create temp output file for JSON report
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tmp:
            output_file = Path(tmp.name)
        
        try:
            # Build schemathesis command
            cmd = [
                self.schemathesis_path,
                "run",
                str(self.openapi_spec),
                f"--base-url={self.base_url}",
                f"--max-examples={max_examples}",
                "--show-errors-tracebacks",
                "--hypothesis-seed=42",  # For reproducibility
                f"--report={output_file}",
            ]
            
            if checks:
                for check in checks:
                    cmd.extend(["--checks", check])
            
            # Run schemathesis
            logger.debug(f"Schemathesis command: {' '.join(cmd)}")
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                logger.error(f"Schemathesis timeout after {timeout}s")
                return self._create_error_suite("schemathesis", f"Timeout after {timeout}s")
            
            duration_ms = (time.time() - start_time) * 1000
            
            # Parse results
            suite = self._parse_schemathesis_results(output_file, duration_ms, stdout, stderr)
            
            self.suites.append(suite)
            logger.info(f"Schemathesis completed: {suite.passed_count}/{suite.total_count} passed")
            
            return suite
            
        finally:
            # Clean up temp file
            if output_file.exists():
                output_file.unlink()
    
    def export_junit_xml(self, output_path: Path) -> None:
        """
        Export test results as JUnit XML.
        
        JUnit XML format is widely supported by CI/CD systems like
        Jenkins, GitLab CI, GitHub Actions, etc.
        
        Args:
            output_path: Path to write XML file
        
        Example:
            >>> runner.export_junit_xml(Path("test-results.xml"))
        """
        root = ET.Element("testsuites")
        
        for suite in self.suites:
            suite_elem = ET.SubElement(root, "testsuite")
            suite_elem.set("name", suite.name)
            suite_elem.set("tests", str(suite.total_count))
            suite_elem.set("failures", str(suite.failed_count))
            suite_elem.set("errors", str(suite.error_count))
            suite_elem.set("skipped", str(suite.skipped_count))
            suite_elem.set("time", str(suite.total_duration_ms / 1000))
            suite_elem.set("timestamp", suite.timestamp.isoformat())
            
            for test in suite.tests:
                test_elem = ET.SubElement(suite_elem, "testcase")
                test_elem.set("name", test.name)
                test_elem.set("time", str(test.duration_ms / 1000))
                test_elem.set("timestamp", test.timestamp.isoformat())
                
                if test.status == TestStatus.FAILED:
                    failure_elem = ET.SubElement(test_elem, "failure")
                    failure_elem.set("message", test.message or "Test failed")
                    if test.stderr:
                        failure_elem.text = test.stderr
                
                elif test.status == TestStatus.ERROR:
                    error_elem = ET.SubElement(test_elem, "error")
                    error_elem.set("message", test.message or "Test error")
                    if test.stderr:
                        error_elem.text = test.stderr
                
                elif test.status == TestStatus.SKIPPED:
                    skipped_elem = ET.SubElement(test_elem, "skipped")
                    skipped_elem.set("message", test.message or "Test skipped")
                
                # Add stdout/stderr
                if test.stdout:
                    stdout_elem = ET.SubElement(test_elem, "system-out")
                    stdout_elem.text = test.stdout
                
                if test.stderr:
                    stderr_elem = ET.SubElement(test_elem, "system-err")
                    stderr_elem.text = test.stderr
        
        # Write XML
        tree = ET.ElementTree(root)
        ET.indent(tree, space="  ")
        tree.write(output_path, encoding="utf-8", xml_declaration=True)
        
        logger.info(f"JUnit XML exported: {output_path}")
    
    def export_json(self, output_path: Path) -> None:
        """
        Export test results as JSON.
        
        Args:
            output_path: Path to write JSON file
        """
        data = {
            "timestamp": datetime.now().isoformat(),
            "openapi_spec": str(self.openapi_spec),
            "base_url": self.base_url,
            "suites": [suite.to_dict() for suite in self.suites],
            "summary": {
                "total_suites": len(self.suites),
                "total_tests": sum(s.total_count for s in self.suites),
                "total_passed": sum(s.passed_count for s in self.suites),
                "total_failed": sum(s.failed_count for s in self.suites),
                "total_duration_ms": sum(s.total_duration_ms for s in self.suites),
            }
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        
        logger.info(f"JSON report exported: {output_path}")
    
    def export_prometheus(self, registry: Optional[Any] = None) -> None:
        """
        Export test metrics to Prometheus.
        
        Args:
            registry: Optional Prometheus registry
        """
        try:
            from prometheus_client import Gauge, Counter
            
            if registry is None:
                from prometheus_client import REGISTRY
                registry = REGISTRY
            
            # Define metrics
            g_success_rate = Gauge(
                "giftgenie_test_success_rate",
                "Test success rate",
                ["suite"],
                registry=registry
            )
            
            c_total_tests = Counter(
                "giftgenie_test_total",
                "Total tests run",
                ["suite", "status"],
                registry=registry
            )
            
            g_duration = Gauge(
                "giftgenie_test_duration_ms",
                "Test suite duration",
                ["suite"],
                registry=registry
            )
            
            # Export metrics
            for suite in self.suites:
                g_success_rate.labels(suite=suite.name).set(suite.success_rate)
                g_duration.labels(suite=suite.name).set(suite.total_duration_ms)
                
                c_total_tests.labels(suite=suite.name, status="passed").inc(suite.passed_count)
                c_total_tests.labels(suite=suite.name, status="failed").inc(suite.failed_count)
                c_total_tests.labels(suite=suite.name, status="skipped").inc(suite.skipped_count)
                c_total_tests.labels(suite=suite.name, status="error").inc(suite.error_count)
            
            logger.info("Prometheus metrics exported")
            
        except ImportError:
            logger.warning("prometheus_client not installed, skipping Prometheus export")
    
    def _check_dredd_installed(self) -> bool:
        """Check if Dredd is installed."""
        try:
            subprocess.run(
                [self.dredd_path, "--version"],
                capture_output=True,
                check=True,
                timeout=5
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def _check_schemathesis_installed(self) -> bool:
        """Check if Schemathesis is installed."""
        try:
            subprocess.run(
                [self.schemathesis_path, "--version"],
                capture_output=True,
                check=True,
                timeout=5
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def _parse_dredd_results(
        self,
        output_file: Path,
        duration_ms: float,
        stdout: bytes,
        stderr: bytes,
    ) -> TestSuite:
        """Parse Dredd JSON output."""
        suite = TestSuite(name="dredd", total_duration_ms=duration_ms)
        
        if not output_file.exists():
            logger.warning("Dredd output file not found, using stdout/stderr")
            # Try to parse from stdout
            return self._parse_dredd_stdout(stdout, stderr, duration_ms)
        
        try:
            with open(output_file, "r") as f:
                data = json.load(f)
            
            # Parse Dredd JSON format
            # Note: Dredd JSON format varies, this is a simplified parser
            for test_data in data.get("tests", []):
                test = TestResult(
                    name=test_data.get("name", "unknown"),
                    status=TestStatus.PASSED if test_data.get("status") == "pass" else TestStatus.FAILED,
                    duration_ms=test_data.get("duration", 0),
                    message=test_data.get("message"),
                )
                suite.tests.append(test)
            
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse Dredd output: {e}")
            return self._parse_dredd_stdout(stdout, stderr, duration_ms)
        
        return suite
    
    def _parse_dredd_stdout(self, stdout: bytes, stderr: bytes, duration_ms: float) -> TestSuite:
        """Parse Dredd output from stdout (fallback)."""
        suite = TestSuite(name="dredd", total_duration_ms=duration_ms)
        
        stdout_str = stdout.decode('utf-8', errors='replace')
        stderr_str = stderr.decode('utf-8', errors='replace')
        
        # Simple heuristic: count "pass" and "fail" in output
        passes = stdout_str.count("pass")
        fails = stdout_str.count("fail")
        
        for i in range(passes):
            suite.tests.append(TestResult(
                name=f"dredd_test_{i+1}",
                status=TestStatus.PASSED,
                stdout=stdout_str,
            ))
        
        for i in range(fails):
            suite.tests.append(TestResult(
                name=f"dredd_test_fail_{i+1}",
                status=TestStatus.FAILED,
                stderr=stderr_str,
            ))
        
        return suite
    
    def _parse_schemathesis_results(
        self,
        output_file: Path,
        duration_ms: float,
        stdout: bytes,
        stderr: bytes,
    ) -> TestSuite:
        """Parse Schemathesis JSON output."""
        suite = TestSuite(name="schemathesis", total_duration_ms=duration_ms)
        
        if not output_file.exists():
            logger.warning("Schemathesis output file not found")
            return suite
        
        try:
            with open(output_file, "r") as f:
                data = json.load(f)
            
            # Parse Schemathesis JSON format
            for endpoint, endpoint_data in data.get("results", {}).items():
                test = TestResult(
                    name=f"schemathesis_{endpoint}",
                    status=TestStatus.PASSED if endpoint_data.get("status") == "success" else TestStatus.FAILED,
                    duration_ms=endpoint_data.get("duration", 0),
                    message=endpoint_data.get("message"),
                )
                suite.tests.append(test)
            
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse Schemathesis output: {e}")
        
        return suite
    
    def _create_error_suite(self, name: str, error_message: str) -> TestSuite:
        """Create error suite for tool not available."""
        suite = TestSuite(name=name)
        suite.tests.append(TestResult(
            name=f"{name}_not_available",
            status=TestStatus.ERROR,
            message=error_message,
        ))
        return suite


# Convenience functions

async def run_dredd_tests(
    openapi_spec: str | Path,
    base_url: str,
    timeout: int = 300,
) -> TestSuite:
    """
    Run Dredd tests (convenience function).
    
    Args:
        openapi_spec: Path to OpenAPI spec
        base_url: Base URL of API
        timeout: Timeout in seconds
    
    Returns:
        TestSuite with results
    """
    runner = TestRunner(openapi_spec=openapi_spec, base_url=base_url)
    return await runner.run_dredd(timeout=timeout)


async def run_schemathesis_tests(
    openapi_spec: str | Path,
    base_url: str,
    max_examples: int = 100,
    timeout: int = 300,
) -> TestSuite:
    """
    Run Schemathesis tests (convenience function).
    
    Args:
        openapi_spec: Path to OpenAPI spec
        base_url: Base URL of API
        max_examples: Max examples per endpoint
        timeout: Timeout in seconds
    
    Returns:
        TestSuite with results
    """
    runner = TestRunner(openapi_spec=openapi_spec, base_url=base_url)
    return await runner.run_schemathesis(max_examples=max_examples, timeout=timeout)

