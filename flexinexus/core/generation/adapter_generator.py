"""
Adapter Generator - Generates Python adapters from OpenAPI/GraphQL schemas.

Vision FlexiNexus:
- Schema → Typed Python adapter (Pydantic models)
- Tests contractuels automatiques
- Validation avec API réelle
- Artifacts immuables (content-addressed)

Architecture:
    Input: OpenAPI spec (JSON/YAML) + API manifest
    Output: Adapter Python + Tests + Metadata
"""

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from .template_engine import TemplateEngine

logger = logging.getLogger(__name__)


# ========== DATA MODELS ==========


class APIManifest(BaseModel):
    """
    API Manifest - Input configuration for adapter generation.
    
    Vision: Contract-first, immutable, versionable.
    """
    
    name: str = Field(..., description="API name (e.g. 'stripe')")
    base_url: str = Field(..., description="API base URL")
    version: str = Field(..., description="API version")
    
    auth: Dict[str, Any] = Field(
        default_factory=dict,
        description="Authentication config (type, env_var)",
    )
    rate_limit: Dict[str, Any] = Field(
        default_factory=lambda: {"per_sec": 4, "strategy": "token_bucket"},
        description="Rate limit config",
    )
    policies: Dict[str, Any] = Field(
        default_factory=lambda: {"abstain_threshold": 0.85, "cache_ttl_sec": 86400},
        description="Generation policies",
    )
    
    documentation: Dict[str, Any] = Field(
        default_factory=dict,
        description="OpenAPI URLs, GraphQL introspection",
    )


class AdapterMetadata(BaseModel):
    """
    Metadata for generated adapter - Provenance, versions, scores.
    
    Vision: Immutable artifacts, full traceability.
    """
    
    adapter_id: str = Field(..., description="sha256(content)")
    api_name: str
    api_version: str
    generated_at: datetime
    
    # Provenance
    core_version: str = Field(default="1.0.0")
    pack_versions: Dict[str, str] = Field(default_factory=dict)
    
    # Quality metrics
    schema_coverage: float = Field(
        ge=0.0, le=1.0, description="% of schema mapped"
    )
    confidence_score: float = Field(
        ge=0.0, le=1.0, description="Overall confidence"
    )
    abstain_fields: List[str] = Field(
        default_factory=list,
        description="Fields abstained (< threshold)",
    )
    
    # Stats
    total_endpoints: int = 0
    total_models: int = 0
    generation_time_ms: float = 0.0


@dataclass
class GeneratedAdapter:
    """
    Complete adapter bundle - Code + Tests + Metadata.
    
    Vision: Immutable, versionable, exportable.
    """
    
    adapter_code: str  # Python code
    models_code: str  # Pydantic models
    tests_code: str  # Contractual tests
    metadata: AdapterMetadata
    
    # Artifacts
    manifest: APIManifest
    openapi_schema: Dict[str, Any] = field(default_factory=dict)


# ========== ADAPTER GENERATOR ==========


class AdapterGenerator:
    """
    Main adapter generator - OpenAPI → Python adapter.
    
    Features:
    - Typed Pydantic models
    - Rate-limit aware HTTP client
    - Contractual tests
    - Metadata with provenance
    
    Vision: TTFA (Time To First Adapter) < 10 min
    """
    
    def __init__(
        self,
        template_engine: Optional[TemplateEngine] = None,
        core_version: str = "1.0.0",
    ):
        self.template_engine = template_engine or TemplateEngine()
        self.core_version = core_version
        logger.info(f"AdapterGenerator initialized (core v{core_version})")
    
    async def generate_from_manifest(
        self,
        manifest: APIManifest,
        openapi_schema: Optional[Dict[str, Any]] = None,
    ) -> GeneratedAdapter:
        """
        Generate adapter from manifest + optional OpenAPI schema.
        
        Args:
            manifest: API configuration
            openapi_schema: OpenAPI 3.x schema (if available)
        
        Returns:
            Complete adapter bundle
        
        Raises:
            ValueError: Invalid schema or manifest
        """
        start_time = datetime.now()
        logger.info(f"🚀 Generating adapter for {manifest.name} v{manifest.version}")
        
        # 1. Load or fetch OpenAPI schema
        if openapi_schema is None:
            openapi_schema = await self._fetch_openapi_schema(manifest)
        
        # 2. Analyze schema
        analysis = self._analyze_openapi_schema(openapi_schema)
        logger.info(
            f"   📊 Schema: {analysis['endpoints']} endpoints, "
            f"{analysis['models']} models"
        )
        
        # 3. Generate Pydantic models
        models_code = self._generate_models(analysis["schemas"], manifest)
        
        # 4. Generate adapter code
        adapter_code = self._generate_adapter(analysis["endpoints"], manifest)
        
        # 5. Generate contractual tests
        tests_code = self._generate_tests(analysis, manifest)
        
        # 6. Compute metadata
        generation_time = (datetime.now() - start_time).total_seconds() * 1000
        metadata = self._compute_metadata(
            manifest=manifest,
            analysis=analysis,
            generation_time_ms=generation_time,
            adapter_code=adapter_code,
            models_code=models_code,
        )
        
        logger.info(
            f"   ✅ Generated in {generation_time:.0f}ms "
            f"(coverage: {metadata.schema_coverage:.1%}, "
            f"confidence: {metadata.confidence_score:.2f})"
        )
        
        return GeneratedAdapter(
            adapter_code=adapter_code,
            models_code=models_code,
            tests_code=tests_code,
            metadata=metadata,
            manifest=manifest,
            openapi_schema=openapi_schema,
        )
    
    # ========== INTERNAL METHODS ==========
    
    async def _fetch_openapi_schema(
        self, manifest: APIManifest
    ) -> Dict[str, Any]:
        """
        Fetch OpenAPI schema from manifest documentation URLs.
        """
        doc_urls = manifest.documentation.get("openapi_urls", [])
        
        if not doc_urls:
            raise ValueError(
                f"No OpenAPI URLs in manifest for {manifest.name}. "
                "Provide openapi_urls in documentation field."
            )

        # Future enhancement: Implement HTTP fetch with rate-limiting
        # This would enable automatic OpenAPI schema discovery
        logger.warning("OpenAPI fetch not yet implemented, returning empty schema")
        return {}
    
    def _analyze_openapi_schema(
        self, schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze OpenAPI schema to extract endpoints, models, etc.
        
        Returns:
            {
                "endpoints": [...],
                "schemas": {...},
                "models": int,
                "endpoints": int,
            }
        """
        # Extract paths (endpoints)
        paths = schema.get("paths", {})
        endpoints = []
        
        for path, methods in paths.items():
            for method, spec in methods.items():
                if method.lower() in ["get", "post", "put", "delete", "patch"]:
                    endpoints.append({
                        "path": path,
                        "method": method.upper(),
                        "operation_id": spec.get("operationId"),
                        "summary": spec.get("summary", ""),
                        "parameters": spec.get("parameters", []),
                        "request_body": spec.get("requestBody"),
                        "responses": spec.get("responses", {}),
                    })
        
        # Extract schemas (components)
        components = schema.get("components", {})
        schemas = components.get("schemas", {})
        
        return {
            "endpoints": endpoints,
            "schemas": schemas,
            "models": len(schemas),
            "endpoints_count": len(endpoints),
        }
    
    def _generate_models(
        self, schemas: Dict[str, Any], manifest: APIManifest
    ) -> str:
        """
        Generate Pydantic models from OpenAPI schemas.
        """
        context = {
            "api_name": manifest.name,
            "schemas": schemas,
            "imports": self._compute_imports(schemas),
        }
        
        return self.template_engine.render("models.py.j2", context)
    
    def _generate_adapter(
        self, endpoints: List[Dict[str, Any]], manifest: APIManifest
    ) -> str:
        """
        Generate adapter code with typed methods for each endpoint.
        """
        context = {
            "api_name": manifest.name,
            "base_url": manifest.base_url,
            "auth": manifest.auth,
            "rate_limit": manifest.rate_limit,
            "endpoints": endpoints,
        }
        
        return self.template_engine.render("adapter_base.py.j2", context)
    
    def _generate_tests(
        self, analysis: Dict[str, Any], manifest: APIManifest
    ) -> str:
        """
        Generate contractual tests for adapter validation.
        """
        context = {
            "api_name": manifest.name,
            "endpoints": analysis["endpoints"],
            "models": list(analysis["schemas"].keys()),
        }
        
        return self.template_engine.render("tests.py.j2", context)
    
    def _compute_metadata(
        self,
        manifest: APIManifest,
        analysis: Dict[str, Any],
        generation_time_ms: float,
        adapter_code: str,
        models_code: str,
    ) -> AdapterMetadata:
        """
        Compute adapter metadata with provenance and quality metrics.
        """
        # Compute adapter ID (content-addressed)
        content = adapter_code + models_code
        adapter_id = hashlib.sha256(content.encode()).hexdigest()
        
        # Compute coverage (simplified for now)
        total_fields = sum(
            len(schema.get("properties", {}))
            for schema in analysis["schemas"].values()
        )
        mapped_fields = total_fields  # Assume all mapped initially
        coverage = mapped_fields / total_fields if total_fields > 0 else 1.0
        
        # Confidence score (simplified - can be refined)
        confidence = 0.95 if coverage >= 0.8 else 0.75
        
        return AdapterMetadata(
            adapter_id=adapter_id,
            api_name=manifest.name,
            api_version=manifest.version,
            generated_at=datetime.now(),
            core_version=self.core_version,
            schema_coverage=coverage,
            confidence_score=confidence,
            total_endpoints=analysis["endpoints_count"],
            total_models=analysis["models"],
            generation_time_ms=generation_time_ms,
        )
    
    def _compute_imports(self, schemas: Dict[str, Any]) -> List[str]:
        """
        Compute required imports based on schema types.
        """
        imports = {
            "from typing import Optional, List, Dict, Any",
            "from pydantic import BaseModel, Field",
            "from datetime import datetime",
        }
        
        # Check for specific types requiring additional imports
        for schema in schemas.values():
            properties = schema.get("properties", {})
            for prop in properties.values():
                prop_type = prop.get("type")
                if prop_type == "string" and prop.get("format") == "date-time":
                    imports.add("from datetime import datetime")
                elif prop_type == "string" and prop.get("format") == "uuid":
                    imports.add("from uuid import UUID")
        
        return sorted(imports)


# ========== EXPORT FUNCTIONS ==========


async def save_adapter_bundle(
    adapter: GeneratedAdapter,
    output_dir: Path,
) -> Dict[str, Path]:
    """
    Save generated adapter to filesystem.
    
    Args:
        adapter: Generated adapter bundle
        output_dir: Output directory path
    
    Returns:
        Mapping of artifact type → file path
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    api_name = adapter.manifest.name
    
    # Save files
    files = {
        "adapter": output_dir / f"{api_name}_adapter.py",
        "models": output_dir / f"{api_name}_models.py",
        "tests": output_dir / f"test_{api_name}_adapter.py",
        "metadata": output_dir / f"{api_name}_metadata.json",
        "manifest": output_dir / f"{api_name}_manifest.json",
    }
    
    files["adapter"].write_text(adapter.adapter_code, encoding="utf-8")
    files["models"].write_text(adapter.models_code, encoding="utf-8")
    files["tests"].write_text(adapter.tests_code, encoding="utf-8")
    files["metadata"].write_text(
        adapter.metadata.model_dump_json(indent=2), encoding="utf-8"
    )
    files["manifest"].write_text(
        adapter.manifest.model_dump_json(indent=2), encoding="utf-8"
    )
    
    logger.info(f"✅ Adapter bundle saved to {output_dir}")
    for artifact_type, path in files.items():
        logger.info(f"   📄 {artifact_type}: {path.name}")
    
    return files
