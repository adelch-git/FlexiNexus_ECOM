"""
Validation Configuration Production - FlexiNexus

Vérifie que FlexiNexus est prêt pour production:
- Configuration complète
- Secrets management
- Rate limiting
- Observability
- Security
- Error handling
"""

import os
import sys
from pathlib import Path
from typing import List, Tuple, Dict, Any
import importlib.util


class ProductionValidator:
    """Validateur de configuration production."""

    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.passed: List[str] = []

    def validate_all(self) -> bool:
        """Exécute toutes les validations."""
        print("🔍 VALIDATION CONFIGURATION PRODUCTION - FlexiNexus")
        print("=" * 70)

        # 1. Environment
        self._validate_environment()

        # 2. Configuration Files
        self._validate_config_files()

        # 3. Security
        self._validate_security()

        # 4. Observability
        self._validate_observability()

        # 5. Error Handling
        self._validate_error_handling()

        # 6. Dependencies
        self._validate_dependencies()

        # 7. Tests
        self._validate_tests()

        # 8. Documentation
        self._validate_documentation()

        # Print Results
        self._print_results()

        return len(self.errors) == 0

    def _validate_environment(self):
        """Valide configuration environment."""
        print("\n📋 1. VALIDATION ENVIRONMENT")
        print("-" * 70)

        # .env.example exists
        env_example = Path(".env.example")
        if env_example.exists():
            self.passed.append("✅ .env.example exists")
        else:
            self.errors.append("❌ .env.example missing")

        # .env.production.example exists
        env_prod_example = Path(".env.production.example")
        if env_prod_example.exists():
            self.passed.append("✅ .env.production.example exists")
        else:
            self.warnings.append("⚠️  .env.production.example missing (recommended)")

        # Check required env vars in .env.example
        if env_example.exists():
            content = env_example.read_text()
            required_vars = [
                "OPENAI_API_KEY",
                "REDIS_URL",
                "LOG_LEVEL",
            ]

            for var in required_vars:
                if var in content:
                    self.passed.append(f"✅ {var} in .env.example")
                else:
                    self.warnings.append(f"⚠️  {var} missing from .env.example")

    def _validate_config_files(self):
        """Valide fichiers de configuration."""
        print("\n⚙️  2. VALIDATION FICHIERS CONFIGURATION")
        print("-" * 70)

        config_files = [
            ("flexinexus/core/config.py", "Core config"),
            ("wrappers/gift_genie/config.py", "Gift Genie config"),
            ("config.py", "Root config (backward compat)"),
        ]

        for file_path, description in config_files:
            path = Path(file_path)
            if path.exists():
                self.passed.append(f"✅ {description}: {file_path}")

                # Check for hardcoded secrets
                content = path.read_text()
                if "sk-" in content or "password" in content.lower():
                    self.warnings.append(f"⚠️  {file_path} might contain hardcoded secrets")
            else:
                self.warnings.append(f"⚠️  {description} missing: {file_path}")

    def _validate_security(self):
        """Valide configuration sécurité."""
        print("\n🔒 3. VALIDATION SÉCURITÉ")
        print("-" * 70)

        # Security middleware
        security_files = [
            "flexinexus/core/security/middleware.py",
            "flexinexus/core/security/rate_limit_decorator.py",
        ]

        for file in security_files:
            path = Path(file)
            if path.exists():
                self.passed.append(f"✅ Security: {file}")
            else:
                self.errors.append(f"❌ Security file missing: {file}")

        # Rate limiter
        rate_limiter = Path("flexinexus/core/reliability/rate_limiter.py")
        if rate_limiter.exists():
            self.passed.append("✅ Rate limiter configured")
        else:
            self.warnings.append("⚠️  Rate limiter not found")

        # CORS configuration
        cors_check = self._check_file_contains(
            "flexinexus/core/security/middleware.py",
            ["CORS", "cors", "CORSMiddleware"]
        )
        if cors_check:
            self.passed.append("✅ CORS middleware configured")
        else:
            self.warnings.append("⚠️  CORS configuration not found")

    def _validate_observability(self):
        """Valide observabilité (metrics, logs, tracing)."""
        print("\n📊 4. VALIDATION OBSERVABILITÉ")
        print("-" * 70)

        # Prometheus metrics
        prometheus_files = [
            "flexinexus/packs/ecommerce/metrics/prometheus.py",
        ]

        for file in prometheus_files:
            path = Path(file)
            if path.exists():
                self.passed.append(f"✅ Prometheus metrics: {file}")
            else:
                self.warnings.append(f"⚠️  Metrics file not found: {file}")

        # Tracing
        tracing_files = [
            "flexinexus/packs/ecommerce/observability/tracing.py",
            "flexinexus/core/observability/tracing.py",
        ]

        tracing_found = False
        for file in tracing_files:
            if Path(file).exists():
                self.passed.append(f"✅ Tracing configured: {file}")
                tracing_found = True
                break

        if not tracing_found:
            self.warnings.append("⚠️  Tracing not configured")

        # Logging
        log_check = self._check_file_contains(
            "flexinexus/core/config.py",
            ["logging", "LOG_LEVEL", "logger"]
        )
        if log_check:
            self.passed.append("✅ Logging configured")
        else:
            self.warnings.append("⚠️  Logging configuration not found")

    def _validate_error_handling(self):
        """Valide gestion d'erreurs."""
        print("\n🚨 5. VALIDATION GESTION ERREURS")
        print("-" * 70)

        # Error handlers
        error_files = [
            "flexinexus/core/reliability/",
        ]

        reliability_dir = Path("flexinexus/core/reliability")
        if reliability_dir.exists():
            py_files = list(reliability_dir.glob("*.py"))
            if py_files:
                self.passed.append(f"✅ Reliability components: {len(py_files)} files")
            else:
                self.warnings.append("⚠️  No reliability components found")
        else:
            self.warnings.append("⚠️  Reliability directory not found")

        # Circuit breaker
        circuit_breaker = Path("flexinexus/packs/ecommerce/utils/circuit_breaker.py")
        if circuit_breaker.exists():
            self.passed.append("✅ Circuit breaker configured")
        else:
            self.warnings.append("⚠️  Circuit breaker not found")

    def _validate_dependencies(self):
        """Valide dépendances."""
        print("\n📦 6. VALIDATION DÉPENDANCES")
        print("-" * 70)

        # requirements files
        req_files = [
            ("requirements.txt", "Main requirements"),
            ("requirements-core.txt", "Core requirements"),
            ("requirements.runtime.txt", "Runtime requirements"),
        ]

        for file, desc in req_files:
            path = Path(file)
            if path.exists():
                self.passed.append(f"✅ {desc}: {file}")

                # Check for version pinning
                content = path.read_text()
                if "==" in content:
                    self.passed.append(f"   ✅ {desc} has pinned versions")
                else:
                    self.warnings.append(f"   ⚠️  {desc} should pin versions (use ==)")
            else:
                self.warnings.append(f"⚠️  {desc} missing: {file}")

    def _validate_tests(self):
        """Valide tests."""
        print("\n🧪 7. VALIDATION TESTS")
        print("-" * 70)

        tests_dir = Path("tests")
        if not tests_dir.exists():
            self.errors.append("❌ Tests directory missing")
            return

        test_files = list(tests_dir.glob("test_*.py"))
        if len(test_files) > 0:
            self.passed.append(f"✅ Tests found: {len(test_files)} files")

            # Check for E2E tests
            e2e_tests = [f for f in test_files if "e2e" in f.name.lower()]
            if e2e_tests:
                self.passed.append(f"✅ E2E tests: {len(e2e_tests)} files")
            else:
                self.warnings.append("⚠️  No E2E tests found")

            # Check for test_flexinexus_e2e_complete.py
            if Path("tests/test_flexinexus_e2e_complete.py").exists():
                self.passed.append("✅ Complete E2E test suite exists")
        else:
            self.errors.append("❌ No test files found")

        # pytest.ini
        if Path("pytest.ini").exists():
            self.passed.append("✅ pytest.ini configured")
        else:
            self.warnings.append("⚠️  pytest.ini missing")

    def _validate_documentation(self):
        """Valide documentation."""
        print("\n📚 8. VALIDATION DOCUMENTATION")
        print("-" * 70)

        docs = [
            ("README.md", "Main README"),
            ("docs/MIGRATION_GUIDE.md", "Migration guide"),
            ("docs/adr/001-core-packs-wrappers-architecture.md", "ADR-001"),
            ("docs/adr/002-bridge-reimplementation-rationale.md", "ADR-002"),
            ("docs/adr/003-suggestions-consolidation.md", "ADR-003"),
            ("docs/adr/004-pack-based-extensibility.md", "ADR-004"),
            (".archives/README.md", "Archive documentation"),
        ]

        for file, desc in docs:
            path = Path(file)
            if path.exists():
                self.passed.append(f"✅ {desc}: {file}")
            else:
                self.errors.append(f"❌ {desc} missing: {file}")

    def _check_file_contains(self, file_path: str, keywords: List[str]) -> bool:
        """Vérifie si un fichier contient des keywords."""
        path = Path(file_path)
        if not path.exists():
            return False

        content = path.read_text().lower()
        return any(keyword.lower() in content for keyword in keywords)

    def _print_results(self):
        """Affiche résultats."""
        print("\n" + "=" * 70)
        print("📊 RÉSULTATS VALIDATION")
        print("=" * 70)

        if self.passed:
            print(f"\n✅ PASSED ({len(self.passed)}):")
            for item in self.passed:
                print(f"   {item}")

        if self.warnings:
            print(f"\n⚠️  WARNINGS ({len(self.warnings)}):")
            for item in self.warnings:
                print(f"   {item}")

        if self.errors:
            print(f"\n❌ ERRORS ({len(self.errors)}):")
            for item in self.errors:
                print(f"   {item}")

        print("\n" + "=" * 70)

        # Score calculation
        total_checks = len(self.passed) + len(self.warnings) + len(self.errors)
        score = (len(self.passed) / total_checks * 100) if total_checks > 0 else 0

        print(f"\n🎯 SCORE PRODUCTION: {score:.0f}%")

        if len(self.errors) == 0 and len(self.warnings) <= 3:
            print("✅ STATUS: PRODUCTION READY! 🚀")
        elif len(self.errors) == 0:
            print("⚠️  STATUS: ALMOST READY (fix warnings)")
        else:
            print("❌ STATUS: NOT READY (fix errors first)")

        print()


def main():
    """Main entry point."""
    validator = ProductionValidator()
    success = validator.validate_all()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
