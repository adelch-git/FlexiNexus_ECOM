# Test Runner Module

Advanced API testing infrastructure for Gift Genie with Dredd and Schemathesis integration.

---

## 🎯 Purpose

The Test Runner module provides **industry-standard API testing** with:
- **Dredd**: OpenAPI documentation-parity testing
- **Schemathesis**: Property-based fuzzing and testing
- **JUnit XML**: CI/CD integration
- **Prometheus**: Metrics monitoring

---

## 📦 Installation

### Dredd (Node.js)
```bash
npm install -g dredd
```

### Schemathesis (Python)
```bash
pip install schemathesis
```

**Note**: Both tools are optional. If not installed, tests will gracefully skip with appropriate error messages.

---

## 🚀 Quick Start

### Basic Usage
```python
from app.core.testing import TestRunner
from pathlib import Path

# Initialize runner
runner = TestRunner(
    openapi_spec=Path("openapi.yaml"),
    base_url="http://localhost:8000"
)

# Run Dredd tests (doc-parity)
dredd_suite = await runner.run_dredd(timeout=300)
print(f"Dredd: {dredd_suite.passed_count}/{dredd_suite.total_count} passed")

# Run Schemathesis tests (fuzzing)
schema_suite = await runner.run_schemathesis(max_examples=100)
print(f"Schema: {schema_suite.passed_count}/{schema_suite.total_count} passed")

# Export results
runner.export_junit_xml(Path("test-results.xml"))
runner.export_json(Path("test-results.json"))
runner.export_prometheus()
```

### Convenience Functions
```python
from app.core.testing import run_dredd_tests, run_schemathesis_tests

# Quick Dredd run
suite = await run_dredd_tests(
    openapi_spec="openapi.yaml",
    base_url="http://localhost:8000"
)

# Quick Schemathesis run
suite = await run_schemathesis_tests(
    openapi_spec="openapi.yaml",
    base_url="http://localhost:8000",
    max_examples=50
)
```

---

## 📊 Data Models

### TestResult
```python
@dataclass
class TestResult:
    name: str                  # Test case name
    status: TestStatus         # PASSED, FAILED, SKIPPED, ERROR
    duration_ms: float         # Execution time
    message: Optional[str]     # Error/failure message
    stdout: Optional[str]      # Standard output
    stderr: Optional[str]      # Standard error
    timestamp: datetime        # Execution timestamp
```

### TestSuite
```python
@dataclass
class TestSuite:
    name: str                  # Suite name
    tests: List[TestResult]    # Test results
    total_duration_ms: float   # Total execution time
    timestamp: datetime        # Suite timestamp
    
    # Computed properties
    @property
    def passed_count(self) -> int
    @property
    def failed_count(self) -> int
    @property
    def success_rate(self) -> float  # 0.0 - 1.0
```

---

## 🔧 Configuration

### Dredd Options
```python
suite = await runner.run_dredd(
    timeout=300,               # Max execution time (seconds)
    reporter="json",           # Reporter format
    only=["GET /api/test"]     # Specific endpoints only
)
```

### Schemathesis Options
```python
suite = await runner.run_schemathesis(
    checks=[                   # Checks to run
        "not_a_server_error",
        "status_code_conformance",
        "response_schema_conformance"
    ],
    max_examples=100,          # Max examples per endpoint
    timeout=300                # Max execution time (seconds)
)
```

---

## 📤 Export Formats

### JUnit XML (CI/CD)
```python
runner.export_junit_xml(Path("test-results.xml"))
```

**Example XML**:
```xml
<testsuites>
  <testsuite name="dredd" tests="10" failures="1" errors="0" time="5.2">
    <testcase name="GET /api/test" time="0.5" />
    <testcase name="POST /api/test" time="0.8">
      <failure message="Expected 200, got 500">...</failure>
    </testcase>
  </testsuite>
</testsuites>
```

**CI/CD Integration**:
- ✅ Jenkins
- ✅ GitLab CI
- ✅ GitHub Actions
- ✅ CircleCI
- ✅ Travis CI

### JSON Report
```python
runner.export_json(Path("test-results.json"))
```

**Example JSON**:
```json
{
  "timestamp": "2025-10-03T12:00:00",
  "openapi_spec": "openapi.yaml",
  "base_url": "http://localhost:8000",
  "suites": [
    {
      "name": "dredd",
      "tests": [...],
      "summary": {
        "total": 10,
        "passed": 9,
        "failed": 1,
        "success_rate": 0.9
      }
    }
  ]
}
```

### Prometheus Metrics
```python
runner.export_prometheus()
```

**Metrics Exported**:
```
giftgenie_test_success_rate{suite="dredd"} 0.9
giftgenie_test_duration_ms{suite="dredd"} 5200
giftgenie_test_total{suite="dredd",status="passed"} 9
giftgenie_test_total{suite="dredd",status="failed"} 1
```

---

## 🎯 Real-World Example

### Complete Testing Workflow
```python
import asyncio
from pathlib import Path
from app.core.testing import TestRunner

async def test_api():
    """Complete API testing workflow."""
    
    # Initialize runner
    runner = TestRunner(
        openapi_spec=Path("openapi.yaml"),
        base_url="http://localhost:8000"
    )
    
    print("🔍 Running Dredd tests (doc-parity)...")
    dredd_suite = await runner.run_dredd(timeout=300)
    
    print(f"   ✅ Passed: {dredd_suite.passed_count}/{dredd_suite.total_count}")
    print(f"   ❌ Failed: {dredd_suite.failed_count}")
    print(f"   ⏱️  Duration: {dredd_suite.total_duration_ms:.0f}ms")
    
    print("\n🔍 Running Schemathesis tests (fuzzing)...")
    schema_suite = await runner.run_schemathesis(max_examples=100)
    
    print(f"   ✅ Passed: {schema_suite.passed_count}/{schema_suite.total_count}")
    print(f"   ❌ Failed: {schema_suite.failed_count}")
    print(f"   ⏱️  Duration: {schema_suite.total_duration_ms:.0f}ms")
    
    # Export results
    print("\n📤 Exporting results...")
    runner.export_junit_xml(Path("test-results.xml"))
    runner.export_json(Path("test-results.json"))
    runner.export_prometheus()
    
    # Overall success
    total_passed = dredd_suite.passed_count + schema_suite.passed_count
    total_tests = dredd_suite.total_count + schema_suite.total_count
    success_rate = total_passed / total_tests if total_tests > 0 else 0
    
    print(f"\n🎯 Overall: {total_passed}/{total_tests} passed ({success_rate:.1%})")
    
    # Exit code for CI/CD
    return 0 if success_rate >= 0.95 else 1

if __name__ == "__main__":
    exit_code = asyncio.run(test_api())
    exit(exit_code)
```

---

## 🔥 GitHub Actions Integration

### `.github/workflows/api-tests.yml`
```yaml
name: API Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Set up Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install schemathesis
          npm install -g dredd
      
      - name: Start API server
        run: |
          uvicorn app.main:app --host 0.0.0.0 --port 8000 &
          sleep 5
      
      - name: Run API tests
        run: |
          python test_api_runner.py
      
      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: test-results
          path: |
            test-results.xml
            test-results.json
      
      - name: Publish test results
        if: always()
        uses: EnricoMi/publish-unit-test-result-action@v2
        with:
          files: test-results.xml
```

---

## 🛠️ Troubleshooting

### Dredd Not Found
```
Error: Dredd not installed
Solution: npm install -g dredd
```

### Schemathesis Not Found
```
Error: Schemathesis not installed
Solution: pip install schemathesis
```

### Timeout Errors
```python
# Increase timeout
suite = await runner.run_dredd(timeout=600)  # 10 minutes
suite = await runner.run_schemathesis(timeout=600)
```

### Specific Endpoints Only
```python
# Test only specific endpoints
suite = await runner.run_dredd(
    only=[
        "GET /api/test",
        "POST /api/test"
    ]
)
```

---

## 📈 Best Practices

### 1. Always Export Results
```python
# Always export for CI/CD and monitoring
runner.export_junit_xml(Path("test-results.xml"))
runner.export_json(Path("test-results.json"))
runner.export_prometheus()
```

### 2. Set Appropriate Timeouts
```python
# Quick tests: 60s
# Normal tests: 300s (5 min)
# Comprehensive tests: 600s (10 min)
suite = await runner.run_schemathesis(timeout=300)
```

### 3. Use Success Rate for CI/CD Gates
```python
# Require 95% success rate
success_rate = suite.success_rate
if success_rate < 0.95:
    raise Exception(f"Test success rate {success_rate:.1%} below 95%")
```

### 4. Run Tests in CI/CD Pipeline
- ✅ On every push
- ✅ On every pull request
- ✅ Before deployment
- ✅ Scheduled nightly runs

---

## 🎯 Success Criteria

### Production Promotion Gates
- **Dredd Success Rate**: ≥ 95%
- **Schemathesis Success Rate**: ≥ 90% (fuzzing more strict)
- **Total Duration**: < 10 minutes
- **Zero Server Errors**: No 5xx responses

### Monitoring Alerts
```prometheus
# Alert if success rate drops below 90%
- alert: APITestFailureRate
  expr: giftgenie_test_success_rate < 0.9
  for: 5m
  annotations:
    summary: "API test failure rate high"
```

---

**Maintained by**: AI CTO - Phase 3 Testing Infrastructure  
**Last updated**: 2025-10-03  
**Version**: 1.0

