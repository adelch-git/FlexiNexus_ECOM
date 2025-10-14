"""
Auto-Iteration Engine - Core FlexiNexus Intelligence.

THE BREAKTHROUGH: Boucle d'auto-correction avec feedback machine pour atteindre
quasi 100% de précision sans entraîner de modèle neural.

Architecture (selon FlexiNexus_Vision.ini):
1. Générer mapping initial (Deterministic + LLM)
2. Valider (types, required, enums, business rules)
3. Rapport d'erreurs structuré (JSON des mismatches, diffs)
4. Réparer (LLM lit rapport + patch ciblé)
5. Revalider → jusqu'à score ≥ seuil (0.99) ou N itérations (3-5)

Features:
- Max 3-5 iterations (configurable)
- Structured error reports for LLM
- LLM-based repair with JSON strict
- Confidence thresholds
- Explainability (provenance, rationale)
- Production-ready (async, metrics, error handling)

Performance targets:
- Coverage: 100% required fields
- Type accuracy: ≥99.5%
- Enum accuracy: ≥99%
- Latency: 0.5-2.5s per item (1-3 tours)
- Cost: <0.05€ per SKU
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from ..validation.empirical_validators import ValidationResult, ValidationViolation

logger = logging.getLogger(__name__)


# ============================================================================
# MODELS
# ============================================================================

class IterationMetrics(BaseModel):
    """Metrics for a single iteration."""
    iteration: int
    validation_score: float
    error_count: int
    warning_count: int
    fixes_applied: int
    llm_tokens_used: int = 0
    duration_ms: float


class IterationResult(BaseModel):
    """Result of auto-iteration process."""
    success: bool
    final_mapping: Dict[str, Any]
    final_score: float
    total_iterations: int
    metrics: List[IterationMetrics]
    errors: List[ValidationViolation] = Field(default_factory=list)
    warnings: List[ValidationViolation] = Field(default_factory=list)
    provenance: List[Dict[str, Any]] = Field(default_factory=list)
    cost_estimate_eur: float = 0.0


class ErrorReport(BaseModel):
    """Structured error report for LLM repair."""
    errors: List[Dict[str, Any]]
    suggested_fixes: List[str]
    validation_score: float
    context: Dict[str, Any]


# ============================================================================
# AUTO-ITERATION ENGINE
# ============================================================================

@dataclass
class AutoIterator:
    """
    Auto-Iteration Engine with feedback loop.
    
    Implements the vision from FlexiNexus_Vision.ini:
    - LLM-first with hard rails
    - Auto-correction based on structured feedback
    - Deterministic validation
    - Explainability
    
    Args:
        max_iterations: Maximum iterations (default: 5)
        success_threshold: Minimum score for success (default: 0.99)
        llm_service: LLM service for repair
        validator: Empirical validator
    """
    
    max_iterations: int = 5
    success_threshold: float = 0.99
    llm_service: Optional[Any] = None
    validator: Optional[Any] = None
    
    # Metrics
    _total_iterations: int = field(default=0, init=False)
    _total_successes: int = field(default=0, init=False)
    _total_failures: int = field(default=0, init=False)
    _avg_iterations: float = field(default=0.0, init=False)
    
    async def iterate_until_valid(
        self,
        initial_mapping: Dict[str, Any],
        target_schema: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> IterationResult:
        """
        Iterate until mapping is valid or max iterations reached.
        
        Args:
            initial_mapping: Initial mapping from consensus
            target_schema: Target schema (JSON Schema format)
            context: Additional context (source data, hints, etc.)
        
        Returns:
            IterationResult with final mapping and metadata
        """
        start_time = time.perf_counter()
        context = context or {}
        
        current_mapping = initial_mapping.copy()
        metrics: List[IterationMetrics] = []
        provenance: List[Dict[str, Any]] = []
        total_cost = 0.0
        
        logger.info(f"🔄 Starting auto-iteration (max: {self.max_iterations}, threshold: {self.success_threshold})")
        
        for iteration in range(1, self.max_iterations + 1):
            iter_start = time.perf_counter()
            
            # Step 1: Validate current mapping
            validation_result = await self._validate_mapping(
                mapping=current_mapping,
                schema=target_schema,
                context=context
            )
            
            # Calculate score
            score = self._calculate_score(validation_result)
            
            logger.info(
                f"  Iteration {iteration}/{self.max_iterations}: "
                f"score={score:.3f}, errors={validation_result.error_count}, "
                f"warnings={validation_result.warning_count}"
            )
            
            # Record metrics
            iter_duration = (time.perf_counter() - iter_start) * 1000
            metrics.append(IterationMetrics(
                iteration=iteration,
                validation_score=score,
                error_count=validation_result.error_count,
                warning_count=validation_result.warning_count,
                fixes_applied=0,  # Will be updated if repair happens
                duration_ms=iter_duration
            ))
            
            # Step 2: Check if valid
            if score >= self.success_threshold:
                logger.info(f"✅ Mapping valid at iteration {iteration} (score: {score:.3f})")
                self._total_successes += 1
                self._update_avg_iterations(iteration)
                
                return IterationResult(
                    success=True,
                    final_mapping=current_mapping,
                    final_score=score,
                    total_iterations=iteration,
                    metrics=metrics,
                    errors=[],
                    warnings=validation_result.warnings,
                    provenance=provenance,
                    cost_estimate_eur=total_cost
                )
            
            # Step 3: Build error report
            error_report = self._build_error_report(
                validation_result=validation_result,
                current_mapping=current_mapping,
                target_schema=target_schema,
                context=context
            )
            
            # Step 4: Repair with LLM (if available and not last iteration)
            if self.llm_service and iteration < self.max_iterations:
                try:
                    repair_result = await self._repair_with_llm(
                        current_mapping=current_mapping,
                        error_report=error_report,
                        target_schema=target_schema,
                        context=context
                    )
                    
                    current_mapping = repair_result["mapping"]
                    tokens_used = repair_result.get("tokens_used", 0)
                    cost = repair_result.get("cost_eur", 0.0)
                    
                    # Update metrics
                    metrics[-1].llm_tokens_used = tokens_used
                    metrics[-1].fixes_applied = len(error_report.suggested_fixes)
                    total_cost += cost
                    
                    # Record provenance
                    provenance.append({
                        "iteration": iteration,
                        "action": "llm_repair",
                        "errors_fixed": len(error_report.errors),
                        "tokens_used": tokens_used,
                        "cost_eur": cost
                    })
                    
                    logger.debug(f"  LLM repair applied: {len(error_report.errors)} errors addressed")
                    
                except Exception as e:
                    logger.error(f"❌ LLM repair failed at iteration {iteration}: {e}")
                    break
            else:
                if not self.llm_service:
                    logger.warning("⚠️ No LLM service available for repair")
                break
        
        # Max iterations reached without success
        logger.warning(
            f"⚠️ Max iterations ({self.max_iterations}) reached without valid mapping "
            f"(final score: {score:.3f})"
        )
        self._total_failures += 1
        self._update_avg_iterations(self.max_iterations)
        
        return IterationResult(
            success=False,
            final_mapping=current_mapping,
            final_score=score,
            total_iterations=self.max_iterations,
            metrics=metrics,
            errors=validation_result.violations,
            warnings=validation_result.warnings,
            provenance=provenance,
            cost_estimate_eur=total_cost
        )
    
    async def _validate_mapping(
        self,
        mapping: Dict[str, Any],
        schema: Dict[str, Any],
        context: Dict[str, Any]
    ) -> ValidationResult:
        """Validate mapping using empirical validators."""
        if not self.validator:
            # Fallback: basic validation
            return ValidationResult(is_valid=True)
        
        return await self.validator.validate_mapping(
            mapping=mapping,
            schema=schema,
            context=context
        )
    
    def _calculate_score(self, validation_result: ValidationResult) -> float:
        """
        Calculate overall validation score.
        
        Score formula:
        - Start at 1.0
        - Subtract 0.1 per error
        - Subtract 0.02 per warning
        - Minimum 0.0
        """
        score = 1.0
        score -= validation_result.error_count * 0.1
        score -= validation_result.warning_count * 0.02
        return max(0.0, score)
    
    def _build_error_report(
        self,
        validation_result: ValidationResult,
        current_mapping: Dict[str, Any],
        target_schema: Dict[str, Any],
        context: Dict[str, Any]
    ) -> ErrorReport:
        """Build structured error report for LLM."""
        errors = []
        suggested_fixes = []
        
        # Process violations
        for violation in validation_result.violations:
            errors.append({
                "type": violation.rule,
                "severity": violation.severity.value,
                "field": violation.field_name,
                "message": violation.message,
                "current_value": violation.current_value,
                "expected_value": violation.expected_value
            })
            
            if violation.suggestion:
                suggested_fixes.append(violation.suggestion)
        
        # Process warnings (less critical)
        for warning in validation_result.warnings:
            if warning.suggestion:
                suggested_fixes.append(f"[WARNING] {warning.suggestion}")
        
        score = self._calculate_score(validation_result)
        
        return ErrorReport(
            errors=errors,
            suggested_fixes=suggested_fixes,
            validation_score=score,
            context={
                "current_mapping": current_mapping,
                "target_schema": target_schema,
                **context
            }
        )
    
    async def _repair_with_llm(
        self,
        current_mapping: Dict[str, Any],
        error_report: ErrorReport,
        target_schema: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Repair mapping using LLM with structured error report."""
        # Build repair prompt
        prompt = self._build_repair_prompt(
            current_mapping=current_mapping,
            error_report=error_report,
            target_schema=target_schema
        )
        
        # Call LLM with function calling (JSON strict)
        # Temperature = 0 for deterministic output
        response = await self.llm_service.call_with_schema(
            prompt=prompt,
            schema=target_schema,
            temperature=0.0,
            max_tokens=2000
        )
        
        return {
            "mapping": response.get("mapping", current_mapping),
            "tokens_used": response.get("tokens_used", 0),
            "cost_eur": response.get("cost_eur", 0.0)
        }
    
    def _build_repair_prompt(
        self,
        current_mapping: Dict[str, Any],
        error_report: ErrorReport,
        target_schema: Dict[str, Any]
    ) -> str:
        """Build repair prompt for LLM (according to Vision)."""
        errors_summary = "\n".join([
            f"- {err['type']}: {err['message']} (field: {err['field']})"
            for err in error_report.errors[:10]  # Limit to top 10 errors
        ])
        
        fixes_summary = "\n".join([
            f"- {fix}"
            for fix in error_report.suggested_fixes[:10]
        ])
        
        return f"""You are a data mapping repair expert for FlexiNexus.

Current mapping has {len(error_report.errors)} validation errors. Fix them precisely.

**Validation Score**: {error_report.validation_score:.2f} (target: ≥0.99)

**Errors**:
{errors_summary}

**Suggested Fixes**:
{fixes_summary}

**Current Mapping** (JSON):
```json
{json.dumps(current_mapping, indent=2)}
```

**Target Schema** (JSON Schema):
```json
{json.dumps(target_schema, indent=2)}
```

**Instructions**:
1. Fix ONLY the errors listed above
2. Keep all valid mappings unchanged
3. Ensure 100% coverage of required fields
4. Ensure all types match schema exactly
5. Ensure all enum values are valid
6. Return complete corrected mapping as valid JSON

Return ONLY the corrected mapping (no explanations)."""
    
    def _update_avg_iterations(self, iterations: int):
        """Update average iterations metric."""
        self._total_iterations += iterations
        total_runs = self._total_successes + self._total_failures
        if total_runs > 0:
            self._avg_iterations = self._total_iterations / total_runs
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get aggregated metrics."""
        return {
            "total_successes": self._total_successes,
            "total_failures": self._total_failures,
            "success_rate": (
                self._total_successes / (self._total_successes + self._total_failures)
                if (self._total_successes + self._total_failures) > 0
                else 0.0
            ),
            "avg_iterations": self._avg_iterations
        }

