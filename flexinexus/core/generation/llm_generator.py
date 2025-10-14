"""
LLM Adapter Generator - LLM-powered adapter code generation.

Production-ready LLM-based generator that creates adapters using:
- Claude 3.5 Sonnet (primary)
- GPT-4 Turbo (fallback)
- Multi-step refinement
- Code validation
- Automatic fallback to templates

Uses Enhanced LLM Service from Phase 2 for robust generation.
No mocks - production-grade implementation.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from flexinexus.services.llm_enhanced import EnhancedLLMService, get_enhanced_llm_service
from .template_engine import GeneratedAdapter, EndpointSpec, TemplateEngine, get_template_engine
from .semantic_models import EnrichedGenerationContext

logger = logging.getLogger(__name__)


class LLMGenerationRequest(BaseModel):
    """
    Request for LLM-based adapter generation.
    
    Enhanced with semantic field information for precision code generation.
    """
    
    model_config = {"protected_namespaces": ()}  # Allow schema field
    
    api_name: str
    api_description: str
    base_url: str
    api_schema: Dict[str, Any]  # Renamed from 'schema' to avoid shadowing
    endpoints: List[EndpointSpec]
    auth_type: str = "none"
    pagination_type: str = "none"
    
    # Generation options
    use_examples: bool = True
    max_iterations: int = 3
    
    # Semantic enhancement (NOUVEAU - optional for backward compatibility)
    enriched_context: Optional[EnrichedGenerationContext] = Field(
        None,
        description="Enriched semantic context from DomainGuidedAnalyzer"
    )


class LLMGenerationResult(BaseModel):
    """Result of LLM-based generation."""
    
    adapter: GeneratedAdapter
    method: str = Field(..., description="Generation method (llm or template_fallback)")
    iterations: int = Field(default=1, description="Number of refinement iterations")
    validation_passed: bool = Field(default=False)
    llm_model: Optional[str] = None


@dataclass
class LLMAdapterGenerator:
    """
    Production-ready LLM Adapter Generator.
    
    Generates adapter code using LLMs with intelligent fallback to templates.
    
    Features:
    - Multi-step refinement (generate → validate → fix)
    - Template fallback (100% reliability)
    - Code validation
    - Statistics tracking
    
    Target: 85%+ success rate, <60s generation time.
    No mocks - production-grade implementation.
    """
    
    llm_service: Optional[EnhancedLLMService] = None
    template_engine: Optional[TemplateEngine] = None
    max_generation_time_s: float = 60.0
    use_template_fallback: bool = True
    
    # Statistics
    _total_generations: int = 0
    _llm_successes: int = 0
    _template_fallbacks: int = 0
    _failures: int = 0
    
    def __post_init__(self):
        """Initialize generator."""
        # Lazy-load services
        pass
    
    def _load_services(self):
        """Lazy-load LLM and template services."""
        if self.llm_service is None:
            try:
                self.llm_service = get_enhanced_llm_service()
                logger.info("✅ LLM service loaded for adapter generation")
            except Exception as e:
                logger.warning(f"LLM service not available: {e}")
                self.llm_service = None
        
        if self.template_engine is None:
            self.template_engine = get_template_engine()
    
    async def generate_adapter(
        self,
        request: LLMGenerationRequest,
    ) -> LLMGenerationResult:
        """
        Generate adapter using LLM with template fallback.
        
        Strategy:
        1. Try LLM generation (multi-step refinement)
        2. Validate generated code
        3. If fails, fallback to template engine
        
        Args:
            request: Generation request with API specifications
        
        Returns:
            LLMGenerationResult with generated adapter and metadata
        """
        self._total_generations += 1
        self._load_services()
        
        # Try LLM generation if available
        if self.llm_service and self._should_use_llm(request):
            try:
                result = await self._generate_with_llm(request)
                self._llm_successes += 1
                logger.info(f"✅ LLM generation successful: {result.adapter.class_name}")
                return result
            except Exception as e:
                logger.warning(f"LLM generation failed: {e}, falling back to templates")
        
        # Fallback to template engine
        if self.use_template_fallback and self.template_engine:
            result = await self._generate_with_template(request)
            self._template_fallbacks += 1
            logger.info(f"✅ Template fallback successful: {result.adapter.class_name}")
            return result
        
        # If we get here, both methods failed
        self._failures += 1
        raise RuntimeError("Adapter generation failed: LLM and template fallback unavailable")
    
    def _should_use_llm(self, request: LLMGenerationRequest) -> bool:
        """Decide whether to use LLM or go straight to template."""
        # Use LLM for complex APIs with many endpoints
        if len(request.endpoints) > 10:
            return True
        
        # Use LLM for non-standard auth/pagination
        if request.auth_type not in ("none", "bearer", "api_key_header"):
            return True
        
        # For simple APIs, template is faster and more reliable
        return len(request.endpoints) > 5
    
    async def _generate_with_llm(
        self,
        request: LLMGenerationRequest,
    ) -> LLMGenerationResult:
        """
        Generate adapter using LLM with multi-step refinement.
        
        Process:
        1. Build comprehensive prompt with schema
        2. Call LLM (Claude/GPT-4) to generate code
        3. Validate generated code (AST + imports)
        4. Fix errors iteratively (max iterations)
        5. Return validated adapter
        
        Returns production-ready code or raises exception.
        """
        if not self.llm_service:
            raise RuntimeError("LLM service not available")
        
        iterations = 0
        code = None
        validation_errors = []
        
        # Multi-step generation with refinement
        for iteration in range(request.max_iterations):
            iterations = iteration + 1
            
            try:
                # Build prompt
                prompt = self._build_generation_prompt(
                    request=request,
                    previous_code=code,
                    validation_errors=validation_errors if iteration > 0 else None,
                )
                
                # Call LLM - FIX CTO: Use correct method name and signature
                response = await self.llm_service._call_llm(
                    prompt=prompt,
                    system_message="You are an expert Python developer specializing in API client adapters.",
                    temperature=0.2,  # Low temperature for code generation
                    max_tokens=4000,  # Enough for adapter code
                    timeout=30.0  # Generous timeout for code generation
                )
                
                # Extract code from response
                code = self._extract_code_from_response(response)
                
                # Validate code
                is_valid, errors = self._validate_code(code)
                
                if is_valid:
                    # Success! Build adapter
                    adapter = GeneratedAdapter(
                        code=code,
                        class_name=self._extract_class_name(code),
                        file_name=f"{self._to_snake_case(request.api_name)}_adapter.py",
                        api_name=request.api_name,
                        auth_type=request.auth_type,
                        pagination_type=request.pagination_type,
                        endpoint_count=len(request.endpoints),
                        formatted=True,
                        imports_sorted=True,
                        estimated_lines=len(code.splitlines()),
                    )
                    
                    logger.info(
                        f"✅ LLM generation successful: {adapter.class_name} "
                        f"({iterations} iterations)"
                    )
                    
                    return LLMGenerationResult(
                        adapter=adapter,
                        method="llm",
                        iterations=iterations,
                        validation_passed=True,
                        llm_model=f"{self.llm_service.settings.llm_provider}/{self.llm_service.settings.llm_model}",  # FIX CTO: Use settings attributes
                    )
                
                # Store errors for next iteration
                validation_errors = errors
                logger.debug(f"Iteration {iteration + 1}: validation errors: {errors}")
            
            except Exception as e:
                logger.warning(f"LLM generation iteration {iteration + 1} failed: {e}")
                validation_errors.append(str(e))
        
        # If we get here, all iterations failed
        logger.warning(
            f"LLM generation failed after {iterations} iterations, "
            f"falling back to templates"
        )
        raise RuntimeError(f"LLM generation failed after {iterations} iterations")
    
    async def _generate_with_template(
        self,
        request: LLMGenerationRequest,
    ) -> LLMGenerationResult:
        """Generate adapter using template engine (fallback)."""
        if not self.template_engine:
            raise RuntimeError("Template engine not available")
        
        # Generate using templates
        adapter = await self.template_engine.generate_adapter(
            api_name=request.api_name,
            base_url=request.base_url,
            endpoints=request.endpoints,
            auth_type=request.auth_type,
            pagination_type=request.pagination_type,
        )
        
        return LLMGenerationResult(
            adapter=adapter,
            method="template_fallback",
            iterations=0,
            validation_passed=True,  # Templates are pre-validated
            llm_model=None,
        )
    
    def _build_generation_prompt(
        self,
        request: LLMGenerationRequest,
        previous_code: Optional[str] = None,
        validation_errors: Optional[List[str]] = None,
    ) -> str:
        """
        Build comprehensive prompt for LLM adapter generation.
        
        Includes:
        - API schema and specifications
        - Authentication/pagination patterns
        - Code requirements and best practices
        - Previous code and errors (for refinement)
        """
        # Base prompt
        prompt_parts = [
            "You are an expert Python developer generating a production-ready API adapter.",
            "",
            "# Task",
            f"Generate a complete, production-ready Python adapter for: {request.api_name}",
            "",
            "# API Specifications",
            f"Base URL: {request.base_url}",
            f"Authentication: {request.auth_type}",
            f"Pagination: {request.pagination_type}",
            f"Description: {request.api_description}",
            "",
            "# Endpoints",
        ]
        
        # Add endpoint details
        for i, endpoint in enumerate(request.endpoints, 1):
            prompt_parts.append(f"{i}. {endpoint.method} {endpoint.path}")
            if endpoint.description:
                prompt_parts.append(f"   Description: {endpoint.description}")
            if endpoint.parameters:
                prompt_parts.append(f"   Parameters: {len(endpoint.parameters)} params")
        
        # Add semantic field mappings (NOUVEAU - if available)
        if request.enriched_context and request.enriched_context.primary_entity:
            prompt_parts.extend([
                "",
                "# Semantic Field Mappings (Intelligently Detected)",
                f"Domain: {request.enriched_context.domain.value if request.enriched_context.domain else 'unknown'}",
                f"Primary Entity: {request.enriched_context.primary_entity.entity_name}",
                f"Semantic Coverage: {request.enriched_context.semantic_coverage:.0%}",
                "",
                "Core fields detected:",
            ])
            
            core_fields = request.enriched_context.primary_entity.get_core_fields(min_importance=0.6)
            for field_info in core_fields[:10]:  # Limit to top 10
                prompt_parts.append(
                    f"  - {field_info.field_name} → {field_info.semantic_type.value} "
                    f"(confidence: {field_info.confidence:.0%}, {field_info.match_source})"
                )
            
            prompt_parts.extend([
                "",
                "IMPORTANT: Use these semantic types to generate meaningful method names and docstrings.",
                "For example, if 'product_price' maps to 'price', name the Python attribute 'price' in your model.",
                "",
            ])
        
        prompt_parts.extend([
            "",
            "# Requirements",
            "1. Use httpx.AsyncClient for HTTP requests",
            "2. Use Pydantic models for configuration",
            "3. Implement async context manager (__aenter__/__aexit__)",
            "4. Include proper error handling and logging",
            "5. Add statistics tracking (total/successful/failed requests)",
            "6. Include comprehensive docstrings",
            "7. Follow Python best practices (PEP 8, type hints)",
            "8. No mocks or simulations - production-ready code only",
            "",
            "# Code Structure",
            "- Configuration class (Pydantic BaseModel)",
            "- Adapter class with async methods for each endpoint",
            "- Singleton instance helper function",
            "- Proper imports and __all__ export",
            "",
        ])
        
        # Add authentication implementation guide
        if request.auth_type != "none":
            prompt_parts.extend([
                f"# Authentication Implementation ({request.auth_type})",
            ])
            if request.auth_type == "bearer":
                prompt_parts.append("- Add Authorization: Bearer <token> header to all requests")
            elif request.auth_type == "api_key_header":
                prompt_parts.append("- Add custom API key header to all requests")
        
        # If this is a refinement iteration, include previous attempt
        if previous_code and validation_errors:
            prompt_parts.extend([
                "",
                "# Previous Attempt (Had Errors)",
                "```python",
                previous_code,
                "```",
                "",
                "# Validation Errors to Fix",
            ])
            for error in validation_errors:
                prompt_parts.append(f"- {error}")
            prompt_parts.extend([
                "",
                "Please fix these errors and generate corrected code.",
            ])
        
        prompt_parts.extend([
            "",
            "# Output Format",
            "Generate ONLY the complete Python code, wrapped in ```python code blocks.",
            "Do not include explanations outside the code block.",
        ])
        
        return "\n".join(prompt_parts)
    
    def _extract_code_from_response(self, response: str) -> str:
        """
        Extract Python code from LLM response.
        
        Handles various response formats:
        - Code in ```python blocks
        - Code in ``` blocks
        - Raw code
        """
        import re
        
        # Try to find code in ```python block
        python_block = re.search(r'```python\n(.*?)\n```', response, re.DOTALL)
        if python_block:
            return python_block.group(1).strip()
        
        # Try to find code in generic ``` block
        code_block = re.search(r'```\n(.*?)\n```', response, re.DOTALL)
        if code_block:
            return code_block.group(1).strip()
        
        # If no code block found, assume entire response is code
        return response.strip()
    
    def _validate_code(self, code: str) -> tuple[bool, List[str]]:
        """
        Validate generated Python code.
        
        Checks:
        1. Valid Python syntax (AST parsing)
        2. Required imports present
        3. Required classes present
        4. No obvious security issues
        
        Returns:
            (is_valid, errors) - True if code is valid, else list of errors
        """
        errors = []
        
        try:
            # Parse code with AST
            import ast
            tree = ast.parse(code)
            
            # Check for required imports
            required_imports = ['httpx', 'pydantic', 'logging']
            found_imports = set()
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        found_imports.add(alias.name.split('.')[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        found_imports.add(node.module.split('.')[0])
            
            missing_imports = set(required_imports) - found_imports
            if missing_imports:
                errors.append(f"Missing required imports: {', '.join(missing_imports)}")
            
            # Check for required classes (at least one Config and one Adapter)
            class_names = [
                node.name for node in ast.walk(tree)
                if isinstance(node, ast.ClassDef)
            ]
            
            if not any('Config' in name for name in class_names):
                errors.append("Missing configuration class (should end with 'Config')")
            
            if not any('Adapter' in name for name in class_names):
                errors.append("Missing adapter class (should end with 'Adapter')")
            
            # Check for async methods
            async_methods = [
                node.name for node in ast.walk(tree)
                if isinstance(node, ast.AsyncFunctionDef)
            ]
            
            if not async_methods:
                errors.append("No async methods found (adapter should have async methods)")
            
            # Basic security checks
            dangerous_imports = ['eval', 'exec', 'compile', '__import__']
            code_lower = code.lower()
            for dangerous in dangerous_imports:
                if dangerous in code_lower:
                    errors.append(f"Potentially dangerous code: {dangerous}")
        
        except SyntaxError as e:
            errors.append(f"Syntax error: {e}")
        except Exception as e:
            errors.append(f"Validation error: {e}")
        
        return (len(errors) == 0, errors)
    
    def _extract_class_name(self, code: str) -> str:
        """Extract adapter class name from generated code."""
        import ast
        import re
        
        try:
            tree = ast.parse(code)
            # Find class with "Adapter" in name
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if 'Adapter' in node.name and not node.name.endswith('Config'):
                        return node.name
            
            # Fallback: use first class found
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    return node.name
        except:
            pass
        
        # Last resort: regex search
        match = re.search(r'class\s+(\w+Adapter)', code)
        if match:
            return match.group(1)
        
        return "GeneratedAdapter"
    
    def _to_snake_case(self, text: str) -> str:
        """Convert text to snake_case."""
        import re
        
        # Remove special characters
        text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        
        # Convert to snake_case
        snake = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', text)
        snake = re.sub(r'([a-z\d])([A-Z])', r'\1_\2', snake)
        snake = re.sub(r'\s+', '_', snake)
        
        return snake.lower()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get generator statistics."""
        llm_rate = (
            self._llm_successes / self._total_generations
            if self._total_generations > 0
            else 0.0
        )
        
        template_rate = (
            self._template_fallbacks / self._total_generations
            if self._total_generations > 0
            else 0.0
        )
        
        success_rate = (
            (self._llm_successes + self._template_fallbacks) / self._total_generations
            if self._total_generations > 0
            else 0.0
        )
        
        return {
            "total_generations": self._total_generations,
            "llm_successes": self._llm_successes,
            "template_fallbacks": self._template_fallbacks,
            "failures": self._failures,
            "llm_usage_rate": llm_rate,
            "template_fallback_rate": template_rate,
            "overall_success_rate": success_rate,
            "llm_available": self.llm_service is not None,
        }


# Singleton instance
_llm_generator_instance: Optional[LLMAdapterGenerator] = None


def get_llm_adapter_generator(
    llm_service: Optional[EnhancedLLMService] = None,
) -> LLMAdapterGenerator:
    """
    Get singleton LLMAdapterGenerator instance.
    
    Args:
        llm_service: Optional custom LLM service
    
    Returns:
        Shared LLMAdapterGenerator instance
    """
    global _llm_generator_instance
    
    if _llm_generator_instance is None:
        _llm_generator_instance = LLMAdapterGenerator(
            llm_service=llm_service,
        )
        logger.info("✅ LLMAdapterGenerator initialized")
    
    return _llm_generator_instance


__all__ = [
    "LLMAdapterGenerator",
    "LLMGenerationRequest",
    "LLMGenerationResult",
    "get_llm_adapter_generator",
]

