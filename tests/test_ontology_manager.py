"""
Tests for Ontology Manager system.

Tests versioning, hot-reload, quality tracking, and promotion strategies.
"""

from __future__ import annotations

import sys
import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "flexinexus"))

from flexinexus.core.ontology.management import (
    OntologyManager,
    OntologyVersion,
    QualityMetrics,
    GenerationMethod,
    PromotionStrategy,
    get_ontology_manager,
    reset_ontology_manager,
)


# Fixtures

@pytest.fixture
def temp_ontology_dir(tmp_path):
    """Provide a temporary directory for ontologies."""
    ontology_dir = tmp_path / "ontology"
    ontology_dir.mkdir()
    yield ontology_dir
    # Cleanup
    if ontology_dir.exists():
        shutil.rmtree(ontology_dir)


@pytest.fixture
def sample_ontology_data():
    """Provide sample ontology data."""
    return {
        "version": "1.0",
        "platform": "test",
        "generated_at": "2025-01-05T00:00:00",
        "concepts": {
            "electronics": {
                "label": "Electronics",
                "synonyms": ["tech", "gadgets"],
                "related_concepts": ["computers", "phones"],
                "attributes": ["brand", "price"],
            },
            "computers": {
                "label": "Computers",
                "synonyms": ["laptops", "desktops"],
                "related_concepts": ["electronics"],
                "attributes": ["cpu", "ram", "storage"],
            },
        },
    }


@pytest.fixture
def manager(temp_ontology_dir):
    """Provide an OntologyManager instance."""
    return OntologyManager(temp_ontology_dir)


# Tests

class TestQualityMetrics:
    """Tests for QualityMetrics."""
    
    def test_quality_metrics_creation(self):
        """Test creating quality metrics."""
        metrics = QualityMetrics(
            overall_score=0.85,
            concept_count=50,
            coverage_score=0.80,
            consistency_score=0.90,
            completeness_score=0.85,
        )
        
        assert metrics.overall_score == 0.85
        assert metrics.concept_count == 50
        assert metrics.coverage_score == 0.80
    
    def test_quality_metrics_to_dict(self):
        """Test converting metrics to dict."""
        metrics = QualityMetrics(
            overall_score=0.75,
            concept_count=30,
            coverage_score=0.70,
            consistency_score=0.80,
            completeness_score=0.75,
            relationships_count=45,
            attributes_count=60,
        )
        
        data = metrics.to_dict()
        
        assert isinstance(data, dict)
        assert data["overall_score"] == 0.75
        assert data["concept_count"] == 30
        assert data["relationships_count"] == 45


class TestOntologyVersion:
    """Tests for OntologyVersion."""
    
    def test_version_creation(self):
        """Test creating ontology version."""
        metrics = QualityMetrics(
            overall_score=0.90,
            concept_count=100,
            coverage_score=0.85,
            consistency_score=0.95,
            completeness_score=0.90,
        )
        
        version = OntologyVersion(
            version_id="v1",
            platform="ebay",
            generated_at=datetime.now(),
            quality_metrics=metrics,
            generation_method=GenerationMethod.AUTO,
        )
        
        assert version.version_id == "v1"
        assert version.platform == "ebay"
        assert version.generation_method == GenerationMethod.AUTO
        assert version.is_active is False
    
    def test_version_to_dict(self):
        """Test converting version to dict."""
        metrics = QualityMetrics(
            overall_score=0.80,
            concept_count=50,
            coverage_score=0.75,
            consistency_score=0.85,
            completeness_score=0.80,
        )
        
        version = OntologyVersion(
            version_id="v2",
            platform="shopify",
            generated_at=datetime.now(),
            quality_metrics=metrics,
            generation_method=GenerationMethod.HYBRID,
            notes="Test version",
        )
        
        data = version.to_dict()
        
        assert isinstance(data, dict)
        assert data["version_id"] == "v2"
        assert data["platform"] == "shopify"
        assert data["generation_method"] == "hybrid"
        assert data["notes"] == "Test version"


class TestOntologyManagerBasics:
    """Tests for basic OntologyManager functionality."""
    
    def test_manager_initialization(self, temp_ontology_dir):
        """Test manager initialization."""
        manager = OntologyManager(temp_ontology_dir)
        
        assert manager.ontology_dir == temp_ontology_dir
        assert manager.versions_dir.exists()
        assert manager.metadata_dir.exists()
        assert manager.promotion_strategy == PromotionStrategy.MANUAL
    
    def test_manager_with_auto_promotion(self, temp_ontology_dir):
        """Test manager with auto-promotion."""
        manager = OntologyManager(
            temp_ontology_dir,
            promotion_strategy=PromotionStrategy.AUTO_QUALITY,
            auto_promote_threshold=0.80,
        )
        
        assert manager.promotion_strategy == PromotionStrategy.AUTO_QUALITY
        assert manager.auto_promote_threshold == 0.80
    
    def test_directory_creation(self, temp_ontology_dir):
        """Test that directories are created."""
        manager = OntologyManager(temp_ontology_dir)
        
        assert (temp_ontology_dir / ".versions").exists()
        assert (temp_ontology_dir / ".metadata").exists()


class TestVersionCreation:
    """Tests for version creation."""
    
    def test_create_first_version(self, manager, sample_ontology_data):
        """Test creating the first version."""
        version_id = manager.create_version(
            platform="test",
            ontology_data=sample_ontology_data,
        )
        
        assert version_id == "v1"
        assert "test" in manager._versions
        assert len(manager._versions["test"]) == 1
    
    def test_create_multiple_versions(self, manager, sample_ontology_data):
        """Test creating multiple versions."""
        v1 = manager.create_version("test", sample_ontology_data)
        
        # Modify data for v2
        data_v2 = dict(sample_ontology_data)
        data_v2["concepts"]["phones"] = {
            "label": "Phones",
            "synonyms": ["smartphones"],
        }
        
        v2 = manager.create_version("test", data_v2)
        
        assert v1 == "v1"
        assert v2 == "v2"
        assert len(manager._versions["test"]) == 2
    
    def test_version_files_created(self, manager, sample_ontology_data):
        """Test that version files are created on disk."""
        version_id = manager.create_version("test", sample_ontology_data)
        
        version_file = manager.versions_dir / "test" / f"{version_id}.yml"
        assert version_file.exists()
    
    def test_duplicate_detection(self, manager, sample_ontology_data):
        """Test that duplicate ontologies are detected."""
        v1 = manager.create_version("test", sample_ontology_data)
        
        # Create same ontology again
        v2 = manager.create_version("test", sample_ontology_data)
        
        # Should return v1 (not create v2)
        assert v2 == v1
        assert len(manager._versions["test"]) == 1
    
    def test_quality_calculation(self, manager, sample_ontology_data):
        """Test automatic quality calculation."""
        version_id = manager.create_version("test", sample_ontology_data)
        
        version = manager.get_version("test", version_id)
        
        assert version is not None
        assert version.quality_metrics.overall_score > 0
        assert version.quality_metrics.concept_count == 2
    
    def test_version_with_custom_quality(self, manager, sample_ontology_data):
        """Test creating version with custom quality metrics."""
        custom_metrics = QualityMetrics(
            overall_score=0.95,
            concept_count=10,
            coverage_score=0.90,
            consistency_score=1.0,
            completeness_score=0.95,
        )
        
        version_id = manager.create_version(
            "test",
            sample_ontology_data,
            quality_metrics=custom_metrics
        )
        
        version = manager.get_version("test", version_id)
        assert version.quality_metrics.overall_score == 0.95


class TestVersionPromotion:
    """Tests for version promotion."""
    
    def test_promote_version(self, manager, sample_ontology_data):
        """Test promoting a version to active."""
        version_id = manager.create_version("test", sample_ontology_data)
        
        result = manager.promote_version("test", version_id)
        
        assert result is True
        assert manager._active_versions["test"] == version_id
        
        version = manager.get_version("test", version_id)
        assert version.is_active is True
        assert version.promoted_at is not None
    
    def test_promote_copies_to_active_location(self, manager, sample_ontology_data):
        """Test that promotion copies file to active location."""
        version_id = manager.create_version("test", sample_ontology_data)
        manager.promote_version("test", version_id)
        
        active_file = manager.ontology_dir / "test" / "concepts.yml"
        assert active_file.exists()
    
    def test_promote_nonexistent_version(self, manager):
        """Test promoting a nonexistent version."""
        result = manager.promote_version("test", "v999")
        
        assert result is False
    
    def test_auto_promotion_manual_strategy(self, temp_ontology_dir, sample_ontology_data):
        """Test that manual strategy doesn't auto-promote."""
        manager = OntologyManager(
            temp_ontology_dir,
            promotion_strategy=PromotionStrategy.MANUAL
        )
        
        # Create high-quality version
        custom_metrics = QualityMetrics(
            overall_score=0.95,
            concept_count=100,
            coverage_score=0.95,
            consistency_score=0.95,
            completeness_score=0.95,
        )
        
        version_id = manager.create_version(
            "test",
            sample_ontology_data,
            quality_metrics=custom_metrics
        )
        
        # Should NOT be auto-promoted
        assert "test" not in manager._active_versions
    
    def test_auto_promotion_always_strategy(self, temp_ontology_dir, sample_ontology_data):
        """Test that always strategy auto-promotes."""
        manager = OntologyManager(
            temp_ontology_dir,
            promotion_strategy=PromotionStrategy.AUTO_ALWAYS
        )
        
        version_id = manager.create_version("test", sample_ontology_data)
        
        # Should be auto-promoted
        assert manager._active_versions.get("test") == version_id
    
    def test_auto_promotion_quality_strategy(self, temp_ontology_dir, sample_ontology_data):
        """Test quality-based auto-promotion."""
        manager = OntologyManager(
            temp_ontology_dir,
            promotion_strategy=PromotionStrategy.AUTO_QUALITY,
            auto_promote_threshold=0.85
        )
        
        # Create high-quality version (above threshold)
        high_quality = QualityMetrics(
            overall_score=0.90,
            concept_count=100,
            coverage_score=0.90,
            consistency_score=0.90,
            completeness_score=0.90,
        )
        
        v1 = manager.create_version(
            "test",
            sample_ontology_data,
            quality_metrics=high_quality
        )
        
        # Should be auto-promoted
        assert manager._active_versions.get("test") == v1


class TestRollback:
    """Tests for version rollback."""
    
    def test_rollback_to_previous(self, manager, sample_ontology_data):
        """Test rollback to previous version."""
        # Create v1
        v1 = manager.create_version("test", sample_ontology_data)
        manager.promote_version("test", v1)
        
        # Create v2
        data_v2 = dict(sample_ontology_data)
        data_v2["concepts"]["new"] = {"label": "New"}
        v2 = manager.create_version("test", data_v2)
        manager.promote_version("test", v2)
        
        # Rollback
        result = manager.rollback("test")
        
        assert result is True
        assert manager._active_versions["test"] == v1
    
    def test_rollback_to_specific_version(self, manager, sample_ontology_data):
        """Test rollback to specific version."""
        v1 = manager.create_version("test", sample_ontology_data)
        manager.promote_version("test", v1)
        
        data_v2 = dict(sample_ontology_data)
        data_v2["version"] = "2.0"
        v2 = manager.create_version("test", data_v2)
        manager.promote_version("test", v2)
        
        data_v3 = dict(sample_ontology_data)
        data_v3["version"] = "3.0"
        v3 = manager.create_version("test", data_v3)
        manager.promote_version("test", v3)
        
        # Rollback to v1
        result = manager.rollback("test", to_version=v1)
        
        assert result is True
        assert manager._active_versions["test"] == v1


class TestMetrics:
    """Tests for metrics and analytics."""
    
    def test_get_metrics(self, manager, sample_ontology_data):
        """Test getting metrics for platform."""
        v1 = manager.create_version("test", sample_ontology_data)
        manager.promote_version("test", v1)
        
        metrics = manager.get_metrics("test")
        
        assert isinstance(metrics, dict)
        assert metrics["platform"] == "test"
        assert metrics["active_version"] == v1
        assert metrics["latest_version"] == v1
        assert metrics["version_count"] == 1
        assert "latest_quality" in metrics
    
    def test_quality_trend(self, manager, sample_ontology_data):
        """Test quality trend calculation."""
        # Create versions with improving quality
        for i in range(5):
            data = dict(sample_ontology_data)
            # Add more concepts each time with better structure
            for j in range(i * 10):
                data["concepts"][f"concept_{i}_{j}"] = {
                    "label": f"Concept {i}_{j}",
                    "synonyms": [f"syn_{j}"],
                    "related_concepts": [f"concept_{i}_{(j+1) % 10}"],
                    "attributes": ["attr1", "attr2"],
                }
            
            manager.create_version("test", data)
        
        metrics = manager.get_metrics("test")
        
        # Quality trend can be improving, stable, or declining
        assert metrics["quality_trend"] in ["improving", "stable", "declining"]
    
    def test_list_versions(self, manager, sample_ontology_data):
        """Test listing versions."""
        v1 = manager.create_version("test", sample_ontology_data)
        v2 = manager.create_version("test", sample_ontology_data)
        
        versions = manager.list_versions("test")
        
        assert len(versions) >= 1  # v2 might be detected as duplicate
        assert all(isinstance(v, OntologyVersion) for v in versions)
    
    def test_compare_versions(self, manager, sample_ontology_data):
        """Test comparing two versions."""
        v1 = manager.create_version("test", sample_ontology_data)
        
        # Create improved version
        data_v2 = dict(sample_ontology_data)
        for i in range(50):
            data_v2["concepts"][f"new_{i}"] = {"label": f"New {i}"}
        
        v2 = manager.create_version("test", data_v2)
        
        comparison = manager.compare_versions("test", v1, v2)
        
        assert comparison["version_a"] == v1
        assert comparison["version_b"] == v2
        assert comparison["content_changed"] is True
        assert comparison["concept_count_diff"] > 0


class TestHotReload:
    """Tests for hot-reload functionality."""
    
    @pytest.mark.asyncio
    async def test_hot_reload_success(self, manager, sample_ontology_data):
        """Test successful hot-reload."""
        # Create and promote version
        v1 = manager.create_version("test", sample_ontology_data)
        manager.promote_version("test", v1)
        
        # Hot-reload
        result = await manager.hot_reload("test")
        
        assert result is True
        assert "test" in manager._loaded_ontologies
    
    @pytest.mark.asyncio
    async def test_hot_reload_no_active_version(self, manager):
        """Test hot-reload when no active version."""
        result = await manager.hot_reload("nonexistent")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_hot_reload_atomic_swap(self, manager, sample_ontology_data):
        """Test that hot-reload performs atomic swap."""
        v1 = manager.create_version("test", sample_ontology_data)
        manager.promote_version("test", v1)
        
        # First reload
        await manager.hot_reload("test")
        old_obj_id = id(manager._loaded_ontologies["test"])
        
        # Create v2
        data_v2 = dict(sample_ontology_data)
        data_v2["version"] = "2.0"
        v2 = manager.create_version("test", data_v2)
        manager.promote_version("test", v2)
        
        # Second reload
        await manager.hot_reload("test")
        new_obj_id = id(manager._loaded_ontologies["test"])
        
        # Object should be different
        assert old_obj_id != new_obj_id


class TestGlobalInstance:
    """Tests for global instance management."""
    
    def test_get_ontology_manager(self, temp_ontology_dir):
        """Test getting global manager instance."""
        reset_ontology_manager()
        
        manager1 = get_ontology_manager(temp_ontology_dir)
        manager2 = get_ontology_manager(temp_ontology_dir)
        
        assert manager1 is manager2
    
    def test_reset_ontology_manager(self, temp_ontology_dir):
        """Test resetting global instance."""
        manager1 = get_ontology_manager(temp_ontology_dir)
        
        reset_ontology_manager()
        
        manager2 = get_ontology_manager(temp_ontology_dir)
        
        assert manager1 is not manager2


# Mark for test categorization
pytestmark = pytest.mark.unit
