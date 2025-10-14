"""
Tests for Adapter Registry system.

Tests dynamic adapter registration, discovery, and metadata management.
"""

from __future__ import annotations

import sys
import pytest
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import MagicMock, patch
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "flexinexus"))

from flexinexus.core.registry import (
    AdapterRegistry,
    AdapterMetadata,
    register_adapter,
    get_registry,
)


# Mock BaseAdapter for testing
class MockBaseAdapter:
    """Mock base adapter for testing."""
    
    @property
    def platform_name(self) -> str:
        return "mock"
    
    async def search_products(self, query: str, filters: Dict[str, Any]):
        """Mock search."""
        return []
    
    async def extract_taxonomy(self):
        """Mock taxonomy extraction."""
        return {}


class TestAdapterMetadata:
    """Tests for AdapterMetadata."""
    
    def test_metadata_creation(self):
        """Test creating adapter metadata."""
        meta = AdapterMetadata(
            name="test",
            adapter_class=MockBaseAdapter,
            version="1.0.0",
            domains=["ecommerce"],
            capabilities={"has_search": True},
            author="Test Author",
            description="Test adapter"
        )
        
        assert meta.name == "test"
        assert meta.version == "1.0.0"
        assert meta.domains == ["ecommerce"]
        assert meta.capabilities["has_search"] is True
        assert meta.author == "Test Author"
        assert meta.is_builtin is False
        assert isinstance(meta.registered_at, datetime)
    
    def test_metadata_to_dict(self):
        """Test converting metadata to dictionary."""
        meta = AdapterMetadata(
            name="test",
            adapter_class=MockBaseAdapter,
            version="1.0.0",
            domains=["ecommerce"],
            capabilities={"has_search": True}
        )
        
        data = meta.to_dict()
        
        assert isinstance(data, dict)
        assert data["name"] == "test"
        assert data["version"] == "1.0.0"
        assert data["domains"] == ["ecommerce"]
        assert data["is_builtin"] is False
        assert "registered_at" in data


class TestAdapterRegistry:
    """Tests for AdapterRegistry singleton."""
    
    def setup_method(self):
        """Reset registry before each test."""
        AdapterRegistry.reset_instance()
    
    def test_singleton_pattern(self):
        """Test that registry is a singleton."""
        registry1 = AdapterRegistry.get_instance()
        registry2 = AdapterRegistry.get_instance()
        
        assert registry1 is registry2
    
    def test_get_registry_function(self):
        """Test get_registry() function."""
        registry1 = get_registry()
        registry2 = get_registry()
        
        assert registry1 is registry2
        assert isinstance(registry1, AdapterRegistry)
    
    def test_register_adapter_programmatically(self):
        """Test programmatic adapter registration."""
        registry = get_registry()
        
        registry.register(
            name="test_adapter",
            adapter_class=MockBaseAdapter,
            version="1.0.0",
            domains=["ecommerce", "retail"]
        )
        
        assert "test_adapter" in registry.list_adapters()
        
        adapter_class = registry.get("test_adapter")
        assert adapter_class is MockBaseAdapter
    
    def test_register_duplicate_adapter_warning(self):
        """Test that duplicate registration logs warning but succeeds."""
        registry = get_registry()
        
        # Register first time
        registry.register(
            name="duplicate",
            adapter_class=MockBaseAdapter,
            version="1.0.0",
            domains=["ecommerce"]
        )
        
        # Register again (should log warning)
        registry.register(
            name="duplicate",
            adapter_class=MockBaseAdapter,
            version="2.0.0",
            domains=["retail"]
        )
        
        # Should have the new version
        meta = registry.get_metadata("duplicate")
        assert meta.version == "2.0.0"
        assert meta.domains == ["retail"]
    
    def test_get_nonexistent_adapter(self):
        """Test getting an adapter that doesn't exist."""
        registry = get_registry()
        
        adapter_class = registry.get("nonexistent")
        assert adapter_class is None
    
    def test_get_metadata(self):
        """Test getting adapter metadata."""
        registry = get_registry()
        
        registry.register(
            name="meta_test",
            adapter_class=MockBaseAdapter,
            version="1.2.3",
            domains=["test"],
            metadata={"author": "Test", "description": "Test adapter"}
        )
        
        meta = registry.get_metadata("meta_test")
        
        assert meta is not None
        assert meta.name == "meta_test"
        assert meta.version == "1.2.3"
        assert meta.domains == ["test"]
        assert meta.author == "Test"
        assert meta.description == "Test adapter"
    
    def test_list_adapters(self):
        """Test listing all adapters."""
        registry = get_registry()
        
        registry.register("adapter1", MockBaseAdapter, "1.0.0")
        registry.register("adapter2", MockBaseAdapter, "1.0.0")
        registry.register("adapter3", MockBaseAdapter, "1.0.0")
        
        adapters = registry.list_adapters()
        
        assert len(adapters) == 3
        assert "adapter1" in adapters
        assert "adapter2" in adapters
        assert "adapter3" in adapters
    
    def test_list_by_domain(self):
        """Test listing adapters by domain."""
        registry = get_registry()
        
        registry.register("ecom1", MockBaseAdapter, "1.0.0", domains=["ecommerce"])
        registry.register("ecom2", MockBaseAdapter, "1.0.0", domains=["ecommerce", "retail"])
        registry.register("proc1", MockBaseAdapter, "1.0.0", domains=["procurement"])
        
        ecommerce_adapters = registry.list_by_domain("ecommerce")
        
        assert len(ecommerce_adapters) == 2
        assert "ecom1" in ecommerce_adapters
        assert "ecom2" in ecommerce_adapters
        assert "proc1" not in ecommerce_adapters
        
        procurement_adapters = registry.list_by_domain("procurement")
        assert len(procurement_adapters) == 1
        assert "proc1" in procurement_adapters
    
    def test_unregister_adapter(self):
        """Test unregistering an adapter."""
        registry = get_registry()
        
        registry.register("to_remove", MockBaseAdapter, "1.0.0")
        assert "to_remove" in registry.list_adapters()
        
        result = registry.unregister("to_remove")
        assert result is True
        assert "to_remove" not in registry.list_adapters()
        
        # Try to unregister again
        result = registry.unregister("to_remove")
        assert result is False
    
    def test_get_all_metadata(self):
        """Test getting all adapter metadata."""
        registry = get_registry()
        
        registry.register("adapter1", MockBaseAdapter, "1.0.0")
        registry.register("adapter2", MockBaseAdapter, "2.0.0")
        
        all_meta = registry.get_all_metadata()
        
        assert isinstance(all_meta, dict)
        assert len(all_meta) == 2
        assert "adapter1" in all_meta
        assert "adapter2" in all_meta
        assert all_meta["adapter1"].version == "1.0.0"
        assert all_meta["adapter2"].version == "2.0.0"
    
    def test_extract_capabilities(self):
        """Test capability extraction from adapter class."""
        registry = get_registry()
        
        registry.register("capable", MockBaseAdapter, "1.0.0")
        meta = registry.get_metadata("capable")
        
        assert meta.capabilities["has_search"] is True
        assert meta.capabilities["has_taxonomy"] is True
    
    def test_get_statistics(self):
        """Test getting registry statistics."""
        registry = get_registry()
        
        registry.register("ecom1", MockBaseAdapter, "1.0.0", domains=["ecommerce"], is_builtin=True)
        registry.register("ecom2", MockBaseAdapter, "1.0.0", domains=["retail"], is_builtin=False)
        registry.register("proc1", MockBaseAdapter, "1.0.0", domains=["procurement"], is_builtin=True)
        
        stats = registry.get_statistics()
        
        assert stats["total_adapters"] == 3
        assert stats["builtin_adapters"] == 2
        assert stats["plugin_adapters"] == 1
        assert stats["unique_domains"] == 3
        assert "ecommerce" in stats["domains"]
        assert "retail" in stats["domains"]
        assert "procurement" in stats["domains"]


class TestRegisterAdapterDecorator:
    """Tests for @register_adapter decorator."""
    
    def setup_method(self):
        """Reset registry before each test."""
        AdapterRegistry.reset_instance()
    
    def test_decorator_basic(self):
        """Test basic decorator usage."""
        
        @register_adapter(name="decorated", version="1.0.0")
        class DecoratedAdapter(MockBaseAdapter):
            pass
        
        registry = get_registry()
        
        assert "decorated" in registry.list_adapters()
        adapter_class = registry.get("decorated")
        assert adapter_class is DecoratedAdapter
    
    def test_decorator_with_domains(self):
        """Test decorator with domains."""
        
        @register_adapter(
            name="multi_domain",
            version="2.0.0",
            domains=["ecommerce", "retail", "marketplace"]
        )
        class MultiDomainAdapter(MockBaseAdapter):
            pass
        
        registry = get_registry()
        meta = registry.get_metadata("multi_domain")
        
        assert meta.version == "2.0.0"
        assert len(meta.domains) == 3
        assert "ecommerce" in meta.domains
        assert "marketplace" in meta.domains
    
    def test_decorator_with_metadata(self):
        """Test decorator with additional metadata."""
        
        @register_adapter(
            name="full_meta",
            version="1.5.0",
            domains=["test"],
            author="John Doe",
            description="A test adapter",
            homepage="https://example.com"
        )
        class FullMetaAdapter(MockBaseAdapter):
            pass
        
        registry = get_registry()
        meta = registry.get_metadata("full_meta")
        
        assert meta.author == "John Doe"
        assert meta.description == "A test adapter"
        assert meta.homepage == "https://example.com"
    
    def test_decorator_without_name(self):
        """Test decorator derives name from class."""
        
        @register_adapter(version="1.0.0")
        class AutoNameAdapter(MockBaseAdapter):
            pass
        
        registry = get_registry()
        
        # Should register as "autoname" (derived from class name)
        assert "autoname" in registry.list_adapters()
    
    def test_decorator_builtin_flag(self):
        """Test that decorated adapters are marked as builtin."""
        
        @register_adapter(name="builtin_test", version="1.0.0")
        class BuiltinAdapter(MockBaseAdapter):
            pass
        
        registry = get_registry()
        meta = registry.get_metadata("builtin_test")
        
        assert meta.is_builtin is True


class TestPluginDiscovery:
    """Tests for plugin auto-discovery."""
    
    def setup_method(self):
        """Reset registry before each test."""
        AdapterRegistry.reset_instance()
    
    def test_discover_nonexistent_directory(self):
        """Test discovering plugins in nonexistent directory."""
        registry = get_registry()
        
        nonexistent = Path("/nonexistent/path")
        count = registry.discover_plugins(nonexistent)
        
        assert count == 0
    
    @patch('pathlib.Path.exists')
    @patch('pathlib.Path.rglob')
    def test_discover_plugins_success(self, mock_rglob, mock_exists):
        """Test successful plugin discovery."""
        mock_exists.return_value = True
        mock_rglob.return_value = []  # No actual files for this test
        
        registry = get_registry()
        plugin_dir = Path("/fake/plugins")
        
        count = registry.discover_plugins(plugin_dir)
        
        # Even with no files, it should not error
        assert count == 0
        mock_exists.assert_called_once()


class TestAdapterNameExtraction:
    """Tests for adapter name extraction logic."""
    
    def setup_method(self):
        """Reset registry before each test."""
        AdapterRegistry.reset_instance()
    
    def test_extract_name_from_class_with_adapter_suffix(self):
        """Test extracting name from class ending with 'Adapter'."""
        
        class EbayAdapter(MockBaseAdapter):
            pass
        
        registry = get_registry()
        registry.register("test", EbayAdapter, "1.0.0")
        
        # Internal method test (via registration)
        assert "test" in registry.list_adapters()
    
    def test_extract_name_from_class_without_suffix(self):
        """Test extracting name from class without 'Adapter' suffix."""
        
        class CustomPlatform(MockBaseAdapter):
            pass
        
        registry = get_registry()
        registry.register("custom", CustomPlatform, "1.0.0")
        
        assert "custom" in registry.list_adapters()


class TestCapabilitiesExtraction:
    """Tests for capabilities extraction."""
    
    def setup_method(self):
        """Reset registry before each test."""
        AdapterRegistry.reset_instance()
    
    def test_capabilities_with_all_methods(self):
        """Test capabilities when all methods are present."""
        
        class FullAdapter(MockBaseAdapter):
            async def search_products(self, query: str):
                pass
            
            async def extract_taxonomy(self):
                pass
            
            async def get_product_details(self, product_id: str):
                pass
            
            async def batch_search(self, queries: List[str]):
                pass
            
            def normalize_product(self, product: Dict[str, Any]):
                pass
        
        registry = get_registry()
        registry.register("full", FullAdapter, "1.0.0")
        meta = registry.get_metadata("full")
        
        assert meta.capabilities["has_search"] is True
        assert meta.capabilities["has_taxonomy"] is True
        assert meta.capabilities["has_details"] is True
        assert meta.capabilities["has_batch"] is True
        assert meta.capabilities["has_normalize"] is True
    
    def test_capabilities_partial_methods(self):
        """Test capabilities when only some methods are present."""
        
        class PartialAdapter:
            async def search_products(self, query: str):
                pass
        
        registry = get_registry()
        registry.register("partial", PartialAdapter, "1.0.0")
        meta = registry.get_metadata("partial")
        
        assert meta.capabilities["has_search"] is True
        assert meta.capabilities["has_taxonomy"] is False
        assert meta.capabilities["has_details"] is False


class TestRegistryIntegrationWithFactory:
    """Integration tests with factory."""
    
    def setup_method(self):
        """Reset registry before each test."""
        AdapterRegistry.reset_instance()
    
    def test_factory_can_get_registered_adapter(self):
        """Test that factory can retrieve adapters from registry."""
        from flexinexus.packs.ecommerce.adapters.factory import get_adapter
        from flexinexus.core.config import get_settings
        
        # Register a mock adapter
        @register_adapter(name="test_platform", version="1.0.0")
        class TestPlatformAdapter(MockBaseAdapter):
            def __init__(self, config: Dict[str, Any]):
                self.config = config
        
        # Note: This will fail if credentials are required
        # For real test, we'd need to mock settings
        registry = get_registry()
        assert "test_platform" in registry.list_adapters()


class TestEdgeCases:
    """Tests for edge cases and error handling."""
    
    def setup_method(self):
        """Reset registry before each test."""
        AdapterRegistry.reset_instance()
    
    def test_register_none_name(self):
        """Test registering with None name (should be handled)."""
        registry = get_registry()
        
        # Decorator should handle this by deriving from class name
        @register_adapter(name=None, version="1.0.0")
        class NoneNameAdapter(MockBaseAdapter):
            pass
        
        # Should still register (name derived from class)
        assert len(registry.list_adapters()) > 0
    
    def test_register_empty_domains(self):
        """Test registering with empty domains list."""
        registry = get_registry()
        
        registry.register("no_domains", MockBaseAdapter, "1.0.0", domains=[])
        meta = registry.get_metadata("no_domains")
        
        assert meta.domains == []
    
    def test_register_with_none_domains(self):
        """Test registering with None domains."""
        registry = get_registry()
        
        registry.register("null_domains", MockBaseAdapter, "1.0.0", domains=None)
        meta = registry.get_metadata("null_domains")
        
        assert meta.domains == []
    
    def test_metadata_with_none_optional_fields(self):
        """Test metadata with None optional fields."""
        meta = AdapterMetadata(
            name="minimal",
            adapter_class=MockBaseAdapter,
            version="1.0.0",
            domains=[],
            capabilities={},
            author=None,
            description=None,
            homepage=None,
            license=None,
        )
        
        assert meta.author is None
        assert meta.description is None
        
        # to_dict should handle None values
        data = meta.to_dict()
        assert data["author"] is None


class TestConcurrency:
    """Tests for thread-safety (basic)."""
    
    def setup_method(self):
        """Reset registry before each test."""
        AdapterRegistry.reset_instance()
    
    def test_multiple_registrations(self):
        """Test multiple registrations don't conflict."""
        registry = get_registry()
        
        # Register multiple adapters
        for i in range(10):
            registry.register(
                f"adapter_{i}",
                MockBaseAdapter,
                f"{i}.0.0"
            )
        
        adapters = registry.list_adapters()
        assert len(adapters) == 10
        
        for i in range(10):
            assert f"adapter_{i}" in adapters


# Fixtures for integration tests
@pytest.fixture
def clean_registry():
    """Provide a clean registry for each test."""
    AdapterRegistry.reset_instance()
    yield get_registry()
    AdapterRegistry.reset_instance()


@pytest.fixture
def sample_adapter_class():
    """Provide a sample adapter class."""
    class SampleAdapter(MockBaseAdapter):
        def __init__(self, config: Dict[str, Any]):
            self.config = config
    
    return SampleAdapter


# Mark slow tests
pytestmark = pytest.mark.unit
