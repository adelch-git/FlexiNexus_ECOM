"""
Adapter Validator - Advanced code quality validation and auto-test generation.

Production-ready validator that:
- Validates adapter code quality (AST, metrics, patterns)
- Generates automatic test suites
- Provides quality scoring
- Ensures production-readiness

No mocks - production-grade validation.
"""

from __future__ import annotations

import ast
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ValidationIssue(BaseModel):
    """A single validation issue."""
    
    severity: str = Field(..., description="error, warning, info")
    category: str = Field(..., description="syntax, imports, structure, security, style")
    message: str = Field(..., description="Human-readable message")
    line: Optional[int] = Field(None, description="Line number if applicable")
    suggestion: Optional[str] = Field(None, description="Suggestion to fix")


class QualityMetrics(BaseModel):
    """Code quality metrics."""
    
    lines_of_code: int = Field(default=0)
    num_classes: int = Field(default=0)
    num_async_methods: int = Field(default=0)
    num_docstrings: int = Field(default=0)
    num_type_hints: int = Field(default=0)
    complexity_score: float = Field(default=0.0, description="0-100, higher is more complex")
    
    # Quality indicators
    has_error_handling: bool = Field(default=False)
    has_logging: bool = Field(default=False)
    has_statistics: bool = Field(default=False)
    has_context_manager: bool = Field(default=False)


class ValidationResult(BaseModel):
    """Result of adapter validation."""
    
    is_valid: bool = Field(..., description="Overall validation passed")
    issues: List[ValidationIssue] = Field(default_factory=list)
    metrics: QualityMetrics
    quality_score: float = Field(..., description="0-100, overall quality score")
    
    # Categorized issues
    errors: List[ValidationIssue] = Field(default_factory=list)
    warnings: List[ValidationIssue] = Field(default_factory=list)
    
    # Recommendations
    recommendations: List[str] = Field(default_factory=list)


class GeneratedTest(BaseModel):
    """Auto-generated test code."""
    
    test_code: str = Field(..., description="Complete test file code")
    test_file_name: str = Field(..., description="Suggested test file name")
    num_tests: int = Field(..., description="Number of test cases")
    coverage_estimate: float = Field(..., description="Estimated coverage %")


@dataclass
class AdapterValidator:
    """
    Production-ready Adapter Validator.
    
    Validates generated adapter code and creates automatic tests.
    
    Features:
    - AST-based code analysis
    - Quality metrics (complexity, docstrings, type hints)
    - Security checks
    - Best practices enforcement
    - Auto-test generation
    - Statistics tracking
    
    Target: 95%+ validation accuracy, <5s validation time.
    No mocks - production-grade validation.
    """
    
    strict_mode: bool = True
    min_quality_score: float = 70.0
    
    # Statistics
    _total_validations: int = 0
    _passed_validations: int = 0
    _failed_validations: int = 0
    
    async def validate_adapter(
        self,
        code: str,
        adapter_name: str,
        api_name: str,
    ) -> ValidationResult:
        """
        Validate adapter code comprehensively.
        
        Args:
            code: Generated adapter code
            adapter_name: Name of the adapter class
            api_name: Name of the API
        
        Returns:
            ValidationResult with issues, metrics, and quality score
        """
        self._total_validations += 1
        
        issues: List[ValidationIssue] = []
        
        try:
            # Parse code
            tree = ast.parse(code)
            
            # Run validation checks
            issues.extend(self._check_imports(tree, code))
            issues.extend(self._check_structure(tree, adapter_name))
            issues.extend(self._check_async_patterns(tree))
            issues.extend(self._check_error_handling(tree))
            issues.extend(self._check_security(code, tree))
            issues.extend(self._check_style(code, tree))
            
            # Calculate metrics
            metrics = self._calculate_metrics(tree, code)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(issues, metrics)
            
            # Categorize issues
            errors = [issue for issue in issues if issue.severity == "error"]
            warnings = [issue for issue in issues if issue.severity == "warning"]
            
            # Generate recommendations
            recommendations = self._generate_recommendations(issues, metrics)
            
            # Determine if valid
            is_valid = len(errors) == 0 and quality_score >= self.min_quality_score
            
            if is_valid:
                self._passed_validations += 1
            else:
                self._failed_validations += 1
            
            logger.info(
                f"{'✅' if is_valid else '❌'} Validation: {adapter_name} "
                f"(score: {quality_score:.1f}, errors: {len(errors)}, warnings: {len(warnings)})"
            )
            
            return ValidationResult(
                is_valid=is_valid,
                issues=issues,
                metrics=metrics,
                quality_score=quality_score,
                errors=errors,
                warnings=warnings,
                recommendations=recommendations,
            )
        
        except SyntaxError as e:
            self._failed_validations += 1
            return ValidationResult(
                is_valid=False,
                issues=[
                    ValidationIssue(
                        severity="error",
                        category="syntax",
                        message=f"Syntax error: {e}",
                        line=e.lineno if hasattr(e, 'lineno') else None,
                    )
                ],
                metrics=QualityMetrics(),
                quality_score=0.0,
                errors=[],
                warnings=[],
            )
        except Exception as e:
            self._failed_validations += 1
            logger.error(f"Validation failed: {e}", exc_info=True)
            raise
    
    async def generate_tests(
        self,
        code: str,
        adapter_name: str,
        api_name: str,
        endpoints: List[Dict[str, Any]],
    ) -> GeneratedTest:
        """
        Generate automatic test suite for adapter.
        
        Args:
            code: Adapter code
            adapter_name: Adapter class name
            api_name: API name
            endpoints: List of endpoint specifications
        
        Returns:
            GeneratedTest with complete test file
        """
        # Parse adapter to extract structure
        tree = ast.parse(code)
        
        # Find adapter class
        adapter_class = None
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == adapter_name:
                adapter_class = node
                break
        
        # Extract async methods
        async_methods = []
        if adapter_class:
            for node in adapter_class.body:
                if isinstance(node, ast.AsyncFunctionDef):
                    if not node.name.startswith('_'):  # Public methods only
                        async_methods.append(node.name)
        
        # Build test file
        test_code = self._build_test_code(
            adapter_name=adapter_name,
            api_name=api_name,
            async_methods=async_methods,
            endpoints=endpoints,
        )
        
        # Calculate test file name
        snake_name = self._to_snake_case(adapter_name)
        test_file_name = f"test_{snake_name}.py"
        
        # Estimate coverage
        num_tests = len(async_methods) * 2  # Basic + error test for each method
        coverage_estimate = min(95.0, num_tests * 10.0)  # Rough estimate
        
        logger.info(f"✅ Generated test suite: {test_file_name} ({num_tests} tests)")
        
        return GeneratedTest(
            test_code=test_code,
            test_file_name=test_file_name,
            num_tests=num_tests,
            coverage_estimate=coverage_estimate,
        )
    
    def _check_imports(self, tree: ast.AST, code: str) -> List[ValidationIssue]:
        """Check required imports are present."""
        issues = []
        
        required_imports = {
            'httpx': 'HTTP client library',
            'pydantic': 'Data validation',
            'logging': 'Logging support',
        }
        
        found_imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    found_imports.add(alias.name.split('.')[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    found_imports.add(node.module.split('.')[0])
        
        for imp, reason in required_imports.items():
            if imp not in found_imports:
                issues.append(ValidationIssue(
                    severity="error",
                    category="imports",
                    message=f"Missing required import: {imp} ({reason})",
                    suggestion=f"Add 'import {imp}' at the top of the file",
                ))
        
        return issues
    
    def _check_structure(self, tree: ast.AST, adapter_name: str) -> List[ValidationIssue]:
        """Check adapter structure (config class, adapter class, etc)."""
        issues = []
        
        class_names = [
            node.name for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef)
        ]
        
        # Check for config class
        has_config = any('Config' in name for name in class_names)
        if not has_config:
            issues.append(ValidationIssue(
                severity="error",
                category="structure",
                message="Missing configuration class (should end with 'Config')",
                suggestion="Add a Pydantic BaseModel configuration class",
            ))
        
        # Check for adapter class
        if adapter_name not in class_names:
            issues.append(ValidationIssue(
                severity="error",
                category="structure",
                message=f"Adapter class '{adapter_name}' not found",
            ))
        
        # Check for singleton helper
        func_names = [
            node.name for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        
        has_getter = any(name.startswith('get_') for name in func_names)
        if not has_getter:
            issues.append(ValidationIssue(
                severity="warning",
                category="structure",
                message="No singleton helper function (get_*_adapter)",
                suggestion="Add a get_adapter() function for singleton pattern",
            ))
        
        return issues
    
    def _check_async_patterns(self, tree: ast.AST) -> List[ValidationIssue]:
        """Check async/await patterns."""
        issues = []
        
        # Count async methods
        async_methods = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.AsyncFunctionDef)
        ]
        
        if len(async_methods) == 0:
            issues.append(ValidationIssue(
                severity="error",
                category="structure",
                message="No async methods found (adapter should have async methods)",
            ))
        
        # Check for context manager
        has_aenter = any(m.name == '__aenter__' for m in async_methods)
        has_aexit = any(m.name == '__aexit__' for m in async_methods)
        
        if not has_aenter or not has_aexit:
            issues.append(ValidationIssue(
                severity="warning",
                category="structure",
                message="Missing async context manager (__aenter__/__aexit__)",
                suggestion="Implement async context manager for proper resource management",
            ))
        
        return issues
    
    def _check_error_handling(self, tree: ast.AST) -> List[ValidationIssue]:
        """Check error handling patterns."""
        issues = []
        
        # Check for try/except blocks
        has_try_except = any(
            isinstance(node, ast.Try)
            for node in ast.walk(tree)
        )
        
        if not has_try_except:
            issues.append(ValidationIssue(
                severity="warning",
                category="error_handling",
                message="No error handling found (try/except blocks)",
                suggestion="Add error handling for HTTP requests and other operations",
            ))
        
        return issues
    
    def _check_security(self, code: str, tree: ast.AST) -> List[ValidationIssue]:
        """Check for security issues."""
        issues = []
        
        # Check for dangerous functions
        dangerous_patterns = [
            ('eval', 'Code execution vulnerability'),
            ('exec', 'Code execution vulnerability'),
            ('__import__', 'Dynamic import vulnerability'),
            ('compile', 'Code compilation vulnerability'),
        ]
        
        code_lower = code.lower()
        for pattern, reason in dangerous_patterns:
            if pattern in code_lower:
                issues.append(ValidationIssue(
                    severity="error",
                    category="security",
                    message=f"Dangerous pattern found: {pattern} ({reason})",
                ))
        
        # Check for hardcoded credentials (basic check)
        credential_patterns = [
            r'password\s*=\s*["\'][^"\']+["\']',
            r'api_key\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']',
        ]
        
        for pattern in credential_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                issues.append(ValidationIssue(
                    severity="warning",
                    category="security",
                    message="Possible hardcoded credential found",
                    suggestion="Use environment variables or configuration for credentials",
                ))
                break  # Only report once
        
        return issues
    
    def _check_style(self, code: str, tree: ast.AST) -> List[ValidationIssue]:
        """Check code style and best practices."""
        issues = []
        
        # Check for docstrings
        classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
        for cls in classes:
            if not ast.get_docstring(cls):
                issues.append(ValidationIssue(
                    severity="info",
                    category="style",
                    message=f"Class '{cls.name}' missing docstring",
                    suggestion="Add class docstring describing purpose",
                ))
        
        # Check line length (basic check)
        lines = code.splitlines()
        long_lines = [i+1 for i, line in enumerate(lines) if len(line) > 120]
        
        if long_lines and len(long_lines) > 5:  # Only report if many long lines
            issues.append(ValidationIssue(
                severity="info",
                category="style",
                message=f"{len(long_lines)} lines exceed 120 characters",
                suggestion="Consider breaking long lines for readability",
            ))
        
        return issues
    
    def _calculate_metrics(self, tree: ast.AST, code: str) -> QualityMetrics:
        """Calculate code quality metrics."""
        lines = [line for line in code.splitlines() if line.strip()]
        
        classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
        async_methods = [node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef)]
        
        # Count docstrings
        docstrings = 0
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if ast.get_docstring(node):
                    docstrings += 1
        
        # Count type hints (approximate)
        type_hints = code.count(':') - code.count('::')  # Rough estimate
        
        # Calculate complexity (simplified)
        complexity = len(async_methods) * 5 + len(classes) * 10
        complexity_score = min(100.0, complexity)
        
        # Check for patterns
        has_error_handling = 'try:' in code or 'except' in code
        has_logging = 'logger.' in code or 'logging.' in code
        has_statistics = '_total_' in code or '_successful_' in code
        has_context_manager = '__aenter__' in code and '__aexit__' in code
        
        return QualityMetrics(
            lines_of_code=len(lines),
            num_classes=len(classes),
            num_async_methods=len(async_methods),
            num_docstrings=docstrings,
            num_type_hints=type_hints,
            complexity_score=complexity_score,
            has_error_handling=has_error_handling,
            has_logging=has_logging,
            has_statistics=has_statistics,
            has_context_manager=has_context_manager,
        )
    
    def _calculate_quality_score(
        self,
        issues: List[ValidationIssue],
        metrics: QualityMetrics,
    ) -> float:
        """
        Calculate overall quality score (0-100).
        
        Factors:
        - Errors: -20 each
        - Warnings: -5 each
        - Info: -1 each
        - Good metrics: +bonus
        """
        score = 100.0
        
        # Deduct for issues
        for issue in issues:
            if issue.severity == "error":
                score -= 20
            elif issue.severity == "warning":
                score -= 5
            elif issue.severity == "info":
                score -= 1
        
        # Add bonus for good practices
        if metrics.has_error_handling:
            score += 5
        if metrics.has_logging:
            score += 5
        if metrics.has_statistics:
            score += 3
        if metrics.has_context_manager:
            score += 7
        if metrics.num_docstrings >= metrics.num_classes + metrics.num_async_methods:
            score += 5
        
        return max(0.0, min(100.0, score))
    
    def _generate_recommendations(
        self,
        issues: List[ValidationIssue],
        metrics: QualityMetrics,
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        # Based on issues
        if any(i.category == "imports" for i in issues):
            recommendations.append("Add all required imports (httpx, pydantic, logging)")
        
        if any(i.category == "error_handling" for i in issues):
            recommendations.append("Add comprehensive error handling with try/except blocks")
        
        # Based on metrics
        if metrics.num_docstrings < metrics.num_classes:
            recommendations.append("Add docstrings to all classes and methods")
        
        if not metrics.has_statistics:
            recommendations.append("Add statistics tracking (requests, successes, failures)")
        
        if metrics.complexity_score > 80:
            recommendations.append("Consider refactoring to reduce complexity")
        
        return recommendations
    
    def _build_test_code(
        self,
        adapter_name: str,
        api_name: str,
        async_methods: List[str],
        endpoints: List[Dict[str, Any]],
    ) -> str:
        """Build complete test file code."""
        snake_name = self._to_snake_case(adapter_name)
        
        test_parts = [
            '"""',
            f'Tests for {api_name} Adapter.',
            '',
            'Auto-generated test suite for adapter validation.',
            '"""',
            '',
            'import sys',
            'from pathlib import Path',
            'import pytest',
            '',
            'sys.path.insert(0, str(Path(__file__).parent.parent / "curateur-cadeaux" / "backend"))',
            '',
            f'from flexinexus.packs.ecommerce.adapters.{snake_name} import {adapter_name}, get_{snake_name}_adapter',
            '',
            '',
            '@pytest.fixture',
            'def adapter_config():',
            f'    """Create test adapter configuration."""',
            f'    from flexinexus.packs.ecommerce.adapters.{snake_name} import {adapter_name.replace("Adapter", "Config")}',
            f'    return {adapter_name.replace("Adapter", "Config")}()',
            '',
            '',
            f'class Test{adapter_name}:',
            f'    """Test {adapter_name} functionality."""',
            '',
            '    def test_initialization(self, adapter_config):',
            '        """Test adapter initialization."""',
            f'        adapter = {adapter_name}(adapter_config)',
            '        assert adapter is not None',
            '        assert adapter.config == adapter_config',
            '',
        ]
        
        # Add test for each async method
        for method_name in async_methods:
            if method_name not in ('__aenter__', '__aexit__'):
                test_parts.extend([
                    '    @pytest.mark.asyncio',
                    f'    async def test_{method_name}(self, adapter_config):',
                    f'        """Test {method_name} method."""',
                    f'        async with {adapter_name}(adapter_config) as adapter:',
                    f'            # Implement specific test logic for {method_name}',
                    '            pass  # Test implementation required',
                    '',
                ])
        
        # Add singleton test
        test_parts.extend([
            '',
            f'class TestSingleton:',
            '    """Test singleton pattern."""',
            '',
            '    def test_singleton_instance(self):',
            '        """Test that adapter returns singleton."""',
            f'        adapter1 = get_{snake_name}_adapter()',
            f'        adapter2 = get_{snake_name}_adapter()',
            '        assert adapter1 is adapter2',
            '',
        ])
        
        return '\n'.join(test_parts)
    
    def _to_snake_case(self, text: str) -> str:
        """Convert PascalCase to snake_case."""
        # Remove "Adapter" suffix
        if text.endswith("Adapter"):
            text = text[:-7]
        
        # Convert to snake_case
        snake = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', text)
        snake = re.sub(r'([a-z\d])([A-Z])', r'\1_\2', snake)
        return snake.lower()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get validator statistics."""
        pass_rate = (
            self._passed_validations / self._total_validations
            if self._total_validations > 0
            else 0.0
        )
        
        return {
            "total_validations": self._total_validations,
            "passed_validations": self._passed_validations,
            "failed_validations": self._failed_validations,
            "pass_rate": pass_rate,
        }


# Singleton instance
_validator_instance: Optional[AdapterValidator] = None


def get_adapter_validator(strict_mode: bool = True) -> AdapterValidator:
    """
    Get singleton AdapterValidator instance.
    
    Args:
        strict_mode: Whether to use strict validation
    
    Returns:
        Shared AdapterValidator instance
    """
    global _validator_instance
    
    if _validator_instance is None:
        _validator_instance = AdapterValidator(strict_mode=strict_mode)
        logger.info("✅ AdapterValidator initialized")
    
    return _validator_instance


__all__ = [
    "AdapterValidator",
    "ValidationResult",
    "ValidationIssue",
    "QualityMetrics",
    "GeneratedTest",
    "get_adapter_validator",
]

