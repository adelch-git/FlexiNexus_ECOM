"""
Tests for AdapterGenerator - Auto-generation from OpenAPI schemas.

Vision FlexiNexus: URL → Adapter < 10 minutes
"""

import pytest
from pathlib import Path
import tempfile
import json

from flexinexus.core.generation.adapter_generator import (
    AdapterGenerator,
    APIManifest,
    AdapterMetadata,
)


class TestAdapterGeneratorBasics:
    """Test basic adapter generation functionality."""
    
    def test_generator_initialization(self):
        """Test generator initializes correctly."""
        gen = AdapterGenerator(core_version="1.0.0")
        
        assert gen is not None
        assert gen.core_version == "1.0.0"
        assert gen.template_engine is not None
    
    def test_api_manifest_validation(self):
        """Test APIManifest Pydantic validation."""
        manifest = APIManifest(
            name="stripe",
            base_url="https://api.stripe.com",
            version="v1",
            auth={"type": "bearer", "env_var": "STRIPE_API_KEY"},
        )
        
        assert manifest.name == "stripe"
        assert manifest.base_url == "https://api.stripe.com"
        assert manifest.version == "v1"
        assert manifest.auth["type"] == "bearer"
    
    def test_adapter_metadata_validation(self):
        """Test AdapterMetadata structure."""
        from datetime import datetime
        
        metadata = AdapterMetadata(
            adapter_id="abc123",
            api_name="stripe",
            api_version="v1",
            generated_at=datetime.now(),
            core_version="1.0.0",
            schema_coverage=0.85,
            confidence_score=0.92,
            total_endpoints=10,
            total_models=5,
            generation_time_ms=1234.5,
        )
        
        assert metadata.adapter_id == "abc123"
        assert 0.0 <= metadata.schema_coverage <= 1.0
        assert 0.0 <= metadata.confidence_score <= 1.0


class TestAdapterGeneratorStripe:
    """Test adapter generation with Stripe API schema."""
    
    @pytest.fixture
    def stripe_manifest(self):
        """Stripe API manifest."""
        return APIManifest(
            name="stripe",
            base_url="https://api.stripe.com",
            version="v1",
            auth={
                "type": "bearer",
                "env_var": "STRIPE_API_KEY",
            },
            rate_limit={
                "per_sec": 4,
                "strategy": "token_bucket",
            },
            policies={
                "abstain_threshold": 0.85,
                "cache_ttl_sec": 86400,
            },
        )
    
    @pytest.fixture
    def stripe_schema_simplified(self):
        """
        Simplified Stripe OpenAPI schema for testing.
        
        Includes:
        - Customer endpoint (GET, POST)
        - Customer model
        """
        return {
            "openapi": "3.0.0",
            "info": {
                "title": "Stripe API",
                "version": "v1",
            },
            "paths": {
                "/v1/customers": {
                    "get": {
                        "operationId": "listCustomers",
                        "summary": "List all customers",
                        "parameters": [
                            {
                                "name": "limit",
                                "in": "query",
                                "schema": {"type": "integer"},
                                "description": "Limit results",
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "Success",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "$ref": "#/components/schemas/CustomerList"
                                        }
                                    }
                                },
                            }
                        },
                    },
                    "post": {
                        "operationId": "createCustomer",
                        "summary": "Create a customer",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "$ref": "#/components/schemas/CustomerCreate"
                                    }
                                }
                            },
                        },
                        "responses": {
                            "200": {
                                "description": "Success",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "$ref": "#/components/schemas/Customer"
                                        }
                                    }
                                },
                            }
                        },
                    },
                },
                "/v1/customers/{id}": {
                    "get": {
                        "operationId": "getCustomer",
                        "summary": "Get a customer",
                        "parameters": [
                            {
                                "name": "id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"},
                                "description": "Customer ID",
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "Success",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "$ref": "#/components/schemas/Customer"
                                        }
                                    }
                                },
                            }
                        },
                    },
                },
            },
            "components": {
                "schemas": {
                    "Customer": {
                        "type": "object",
                        "title": "Customer",
                        "description": "Stripe customer object",
                        "properties": {
                            "id": {
                                "type": "string",
                                "description": "Unique identifier",
                            },
                            "email": {
                                "type": "string",
                                "description": "Customer email",
                            },
                            "name": {
                                "type": "string",
                                "description": "Customer name",
                            },
                            "created": {
                                "type": "integer",
                                "description": "Unix timestamp",
                            },
                        },
                        "required": ["id", "email"],
                    },
                    "CustomerCreate": {
                        "type": "object",
                        "properties": {
                            "email": {"type": "string"},
                            "name": {"type": "string"},
                        },
                        "required": ["email"],
                    },
                    "CustomerList": {
                        "type": "object",
                        "properties": {
                            "data": {
                                "type": "array",
                                "items": {
                                    "$ref": "#/components/schemas/Customer"
                                },
                            },
                            "has_more": {"type": "boolean"},
                        },
                    },
                }
            },
        }
    
    @pytest.mark.asyncio
    async def test_generate_stripe_adapter(
        self, stripe_manifest, stripe_schema_simplified
    ):
        """Test generating Stripe adapter from schema."""
        gen = AdapterGenerator()
        
        # Generate adapter
        adapter = await gen.generate_from_manifest(
            manifest=stripe_manifest,
            openapi_schema=stripe_schema_simplified,
        )
        
        # Verify adapter structure
        assert adapter is not None
        assert adapter.adapter_code
        assert adapter.models_code
        assert adapter.tests_code
        assert adapter.metadata
        
        # Verify metadata
        assert adapter.metadata.api_name == "stripe"
        assert adapter.metadata.total_endpoints == 3
        assert adapter.metadata.total_models == 3
        assert adapter.metadata.schema_coverage > 0.0
    
    @pytest.mark.asyncio
    async def test_generated_code_contains_key_elements(
        self, stripe_manifest, stripe_schema_simplified
    ):
        """Test generated code contains expected elements."""
        gen = AdapterGenerator()
        adapter = await gen.generate_from_manifest(
            manifest=stripe_manifest,
            openapi_schema=stripe_schema_simplified,
        )
        
        # Check adapter code
        assert "StripeAdapter" in adapter.adapter_code
        assert "class StripeAdapter:" in adapter.adapter_code
        assert "async def" in adapter.adapter_code
        assert "rate_limiter" in adapter.adapter_code
        assert "circuit_breaker" in adapter.adapter_code
        
        # Check models code
        assert "class Customer" in adapter.models_code
        assert "BaseModel" in adapter.models_code
        assert "from pydantic import" in adapter.models_code
        
        # Check tests code
        assert "class TestStripeAdapter" in adapter.tests_code
        assert "@pytest.mark.asyncio" in adapter.tests_code
        assert "async def test_" in adapter.tests_code
    
    @pytest.mark.asyncio
    async def test_save_adapter_bundle(
        self, stripe_manifest, stripe_schema_simplified
    ):
        """Test saving adapter bundle to filesystem."""
        from flexinexus.core.generation.adapter_generator import save_adapter_bundle
        
        gen = AdapterGenerator()
        adapter = await gen.generate_from_manifest(
            manifest=stripe_manifest,
            openapi_schema=stripe_schema_simplified,
        )
        
        # Save to temporary directory
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir)
            files = await save_adapter_bundle(adapter, output_dir)
            
            # Verify files exist
            assert files["adapter"].exists()
            assert files["models"].exists()
            assert files["tests"].exists()
            assert files["metadata"].exists()
            assert files["manifest"].exists()
            
            # Verify file contents
            assert files["adapter"].read_text(encoding="utf-8")
            assert files["models"].read_text(encoding="utf-8")
            assert files["tests"].read_text(encoding="utf-8")
            
            # Verify metadata JSON
            metadata_json = json.loads(
                files["metadata"].read_text(encoding="utf-8")
            )
            assert metadata_json["api_name"] == "stripe"
            assert metadata_json["adapter_id"]


class TestAdapterGeneratorQuality:
    """Test quality guarantees (Vision FlexiNexus)."""
    
    @pytest.fixture
    def minimal_schema(self):
        """Minimal OpenAPI schema."""
        return {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0"},
            "paths": {
                "/test": {
                    "get": {
                        "operationId": "getTest",
                        "summary": "Test endpoint",
                        "responses": {
                            "200": {"description": "OK"}
                        },
                    }
                }
            },
            "components": {"schemas": {}},
        }
    
    @pytest.mark.asyncio
    async def test_generation_time_under_10_seconds(self, minimal_schema):
        """Test generation completes in < 10 seconds (TTFA goal)."""
        import time
        
        manifest = APIManifest(
            name="test",
            base_url="https://api.test.com",
            version="1.0",
        )
        
        gen = AdapterGenerator()
        
        start = time.time()
        adapter = await gen.generate_from_manifest(manifest, minimal_schema)
        elapsed = time.time() - start
        
        # Should be very fast for minimal schema
        assert elapsed < 1.0  # Even stricter than 10s goal
        assert adapter.metadata.generation_time_ms < 10000
    
    @pytest.mark.asyncio
    async def test_adapter_id_is_content_addressed(self, minimal_schema):
        """Test adapter ID is sha256(content) for immutability."""
        import hashlib
        
        manifest = APIManifest(
            name="test",
            base_url="https://api.test.com",
            version="1.0",
        )
        
        gen = AdapterGenerator()
        adapter = await gen.generate_from_manifest(manifest, minimal_schema)
        
        # Compute expected ID
        content = adapter.adapter_code + adapter.models_code
        expected_id = hashlib.sha256(content.encode()).hexdigest()
        
        assert adapter.metadata.adapter_id == expected_id
    
    @pytest.mark.asyncio
    async def test_coverage_and_confidence_metrics(self, minimal_schema):
        """Test metadata includes coverage and confidence scores."""
        manifest = APIManifest(
            name="test",
            base_url="https://api.test.com",
            version="1.0",
        )
        
        gen = AdapterGenerator()
        adapter = await gen.generate_from_manifest(manifest, minimal_schema)
        
        # Metrics should be in valid ranges
        assert 0.0 <= adapter.metadata.schema_coverage <= 1.0
        assert 0.0 <= adapter.metadata.confidence_score <= 1.0
        
        # For complete schema, coverage should be high
        assert adapter.metadata.schema_coverage >= 0.8
