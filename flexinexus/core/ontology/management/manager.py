"""
Ontology Manager - Production-grade ontology lifecycle management.

Features:
- Git-like versioning (v1, v2, v3...)
- Hot-reload with zero downtime
- Quality metrics and tracking
- Automatic promotion based on quality
- Rollback support
- Incremental regeneration
- Change detection
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import shutil
import yaml
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from enum import Enum

from flexinexus.core.security import safe_path_join, validate_platform_name, validate_version_id, PathTraversalError

logger = logging.getLogger(__name__)


class GenerationMethod(str, Enum):
    """Ontology generation methods."""
    AUTO = "auto"
    MANUAL = "manual"
    HYBRID = "hybrid"
    DYNAMIC = "dynamic"


class PromotionStrategy(str, Enum):
    """Version promotion strategies."""
    MANUAL = "manual"  # Require explicit promotion
    AUTO_QUALITY = "auto_quality"  # Auto-promote if quality > threshold
    AUTO_ALWAYS = "auto_always"  # Always promote latest


@dataclass
class QualityMetrics:
    """Quality metrics for an ontology version."""
    overall_score: float  # 0.0 to 1.0
    concept_count: int
    coverage_score: float
    consistency_score: float
    completeness_score: float
    
    # Detailed metrics
    relationships_count: int = 0
    attributes_count: int = 0
    missing_fields: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "overall_score": self.overall_score,
            "concept_count": self.concept_count,
            "coverage_score": self.coverage_score,
            "consistency_score": self.consistency_score,
            "completeness_score": self.completeness_score,
            "relationships_count": self.relationships_count,
            "attributes_count": self.attributes_count,
            "missing_fields": self.missing_fields,
            "warnings": self.warnings,
        }


@dataclass
class OntologyVersion:
    """Ontology version metadata."""
    version_id: str
    platform: str
    generated_at: datetime
    quality_metrics: QualityMetrics
    generation_method: GenerationMethod
    
    # Optional metadata
    parent_version: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    file_path: Optional[Path] = None
    content_hash: Optional[str] = None
    notes: Optional[str] = None
    promoted_at: Optional[datetime] = None
    is_active: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "version_id": self.version_id,
            "platform": self.platform,
            "generated_at": self.generated_at.isoformat(),
            "quality_metrics": self.quality_metrics.to_dict(),
            "generation_method": self.generation_method.value,
            "parent_version": self.parent_version,
            "tags": self.tags,
            "file_path": str(self.file_path) if self.file_path else None,
            "content_hash": self.content_hash,
            "notes": self.notes,
            "promoted_at": self.promoted_at.isoformat() if self.promoted_at else None,
            "is_active": self.is_active,
        }


class OntologyManager:
    """
    Production-grade ontology manager.
    
    Features:
    - Version control (v1, v2, v3...)
    - Hot-reload without downtime
    - Quality tracking
    - Automatic promotion
    - Rollback support
    - Change detection
    
    Example:
        manager = OntologyManager(Path("ontology"))
        
        # Create new version
        version_id = manager.create_version(
            platform="ebay",
            ontology_data=data,
            quality_score=0.95
        )
        
        # Promote to production
        manager.promote_version("ebay", version_id)
        
        # Hot-reload
        await manager.hot_reload("ebay")
    """
    
    def __init__(
        self,
        ontology_dir: Path,
        promotion_strategy: PromotionStrategy = PromotionStrategy.MANUAL,
        auto_promote_threshold: float = 0.85,
    ):
        """
        Initialize Ontology Manager.
        
        Args:
            ontology_dir: Base directory for ontologies
            promotion_strategy: Strategy for promoting versions
            auto_promote_threshold: Quality threshold for auto-promotion
        """
        self.ontology_dir = Path(ontology_dir)
        self.versions_dir = self.ontology_dir / ".versions"
        self.metadata_dir = self.ontology_dir / ".metadata"
        
        # Create directories
        self.versions_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        
        # Configuration
        self.promotion_strategy = promotion_strategy
        self.auto_promote_threshold = auto_promote_threshold
        
        # Runtime state
        self._loaded_ontologies: Dict[str, Any] = {}
        self._versions: Dict[str, List[OntologyVersion]] = {}
        self._active_versions: Dict[str, str] = {}  # platform -> version_id
        self._locks: Dict[str, asyncio.Lock] = {}  # Per-platform locks
        
        # Load existing versions
        self._load_versions()
        
        logger.info(
            f"OntologyManager initialized (dir: {ontology_dir}, "
            f"strategy: {promotion_strategy.value})"
        )
    
    async def hot_reload(self, platform: str) -> bool:
        """
        Hot-reload ontology without downtime.
        
        Atomically swaps the loaded ontology with the active version.
        
        Args:
            platform: Platform name
        
        Returns:
            True if successful
        """
        lock = self._get_lock(platform)
        
        async with lock:
            try:
                # Load active version
                active_version_id = self._active_versions.get(platform)
                if not active_version_id:
                    logger.warning(f"No active version for {platform}")
                    return False
                
                # Load ontology data
                new_ontology = await self._load_ontology_data(platform, active_version_id)
                
                # Validate
                if not self._validate_ontology(new_ontology):
                    logger.error(f"Validation failed for {platform} {active_version_id}")
                    return False
                
                # Atomic swap
                old_ontology = self._loaded_ontologies.get(platform)
                self._loaded_ontologies[platform] = new_ontology
                
                logger.info(f"✅ Hot-reloaded ontology: {platform} ({active_version_id})")
                
                # Cleanup old (if needed)
                if old_ontology:
                    del old_ontology
                
                return True
                
            except Exception as e:
                logger.error(f"Hot-reload failed for {platform}: {e}", exc_info=True)
                return False
    
    def create_version(
        self,
        platform: str,
        ontology_data: Dict[str, Any],
        quality_metrics: Optional[QualityMetrics] = None,
        generation_method: GenerationMethod = GenerationMethod.AUTO,
        notes: Optional[str] = None,
    ) -> str:
        """
        Create new ontology version.
        
        Args:
            platform: Platform name (validated for security)
            ontology_data: Ontology data (concepts, relationships, etc.)
            quality_metrics: Quality metrics (calculated if not provided)
            generation_method: How the ontology was generated
            notes: Optional notes about this version
        
        Returns:
            version_id (e.g., "v1", "v2", "v3")
        
        Raises:
            InvalidInputError: If platform name is invalid
            PathTraversalError: If path traversal is detected
        """
        # Security: Validate platform name
        platform = validate_platform_name(platform)
        
        # Calculate quality if not provided
        if quality_metrics is None:
            quality_metrics = self._calculate_quality(ontology_data)
        
        # Generate version ID
        version_num = len(self._versions.get(platform, [])) + 1
        version_id = f"v{version_num}"
        
        # Calculate hash
        content_hash = self._hash_ontology(ontology_data)
        
        # Check for duplicates
        if self._is_duplicate(platform, content_hash):
            logger.warning(
                f"Ontology for {platform} is identical to existing version, skipping"
            )
            # Return latest version ID
            return self._versions[platform][-1].version_id
        
        # Security: Use safe path join
        version_path = safe_path_join(self.versions_dir, platform, f"{version_id}.yml")
        version_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(version_path, 'w', encoding='utf-8') as f:
            yaml.dump(ontology_data, f, allow_unicode=True, sort_keys=False)
        
        # Create metadata
        version = OntologyVersion(
            version_id=version_id,
            platform=platform,
            generated_at=datetime.now(),
            quality_metrics=quality_metrics,
            generation_method=generation_method,
            parent_version=self._get_latest_version_id(platform),
            file_path=version_path,
            content_hash=content_hash,
            notes=notes,
        )
        
        # Store
        if platform not in self._versions:
            self._versions[platform] = []
        self._versions[platform].append(version)
        
        # Save metadata
        self._save_version_metadata(version)
        
        logger.info(
            f"Created ontology version: {platform} {version_id} "
            f"(quality: {quality_metrics.overall_score:.3f})"
        )
        
        # Auto-promote if configured
        if self._should_auto_promote(quality_metrics):
            self.promote_version(platform, version_id)
        
        return version_id
    
    def promote_version(self, platform: str, version_id: str) -> bool:
        """
        Promote version to active (production).
        
        Args:
            platform: Platform name (validated for security)
            version_id: Version to promote (validated for security)
        
        Returns:
            True if successful
        
        Raises:
            InvalidInputError: If inputs are invalid
            PathTraversalError: If path traversal is detected
        """
        # Security: Validate inputs
        platform = validate_platform_name(platform)
        version_id = validate_version_id(version_id)
        
        version = self._find_version(platform, version_id)
        if not version:
            logger.error(f"Version not found: {platform} {version_id}")
            return False
        
        # Security: Copy to active location using safe path
        active_path = safe_path_join(self.ontology_dir, platform, "concepts.yml")
        active_path.parent.mkdir(parents=True, exist_ok=True)
        
        if version.file_path and version.file_path.exists():
            shutil.copy(version.file_path, active_path)
        else:
            logger.error(f"Version file not found: {version.file_path}")
            return False
        
        # Update metadata
        old_active = self._active_versions.get(platform)
        if old_active:
            old_version = self._find_version(platform, old_active)
            if old_version:
                old_version.is_active = False
        
        version.is_active = True
        version.promoted_at = datetime.now()
        self._active_versions[platform] = version_id
        
        # Save metadata
        self._save_version_metadata(version)
        self._save_active_versions()
        
        logger.info(f"✅ Promoted {platform} {version_id} to production")
        return True
    
    def rollback(self, platform: str, to_version: Optional[str] = None) -> bool:
        """
        Rollback to previous version.
        
        Args:
            platform: Platform name
            to_version: Version to rollback to (defaults to previous)
        
        Returns:
            True if successful
        """
        if to_version is None:
            # Rollback to previous
            versions = self._versions.get(platform, [])
            active_id = self._active_versions.get(platform)
            
            if not active_id or len(versions) < 2:
                logger.error("No previous version to rollback to")
                return False
            
            # Find previous version
            active_idx = next(
                (i for i, v in enumerate(versions) if v.version_id == active_id),
                None
            )
            
            if active_idx is None or active_idx == 0:
                logger.error("Cannot find previous version")
                return False
            
            to_version = versions[active_idx - 1].version_id
        
        logger.info(f"Rolling back {platform} to {to_version}")
        return self.promote_version(platform, to_version)
    
    def get_metrics(self, platform: str) -> Dict[str, Any]:
        """
        Get quality metrics for platform.
        
        Args:
            platform: Platform name
        
        Returns:
            Metrics dictionary
        """
        versions = self._versions.get(platform, [])
        if not versions:
            return {"error": "No versions found"}
        
        latest = versions[-1]
        active_id = self._active_versions.get(platform)
        active_version = self._find_version(platform, active_id) if active_id else None
        
        return {
            "platform": platform,
            "active_version": active_id,
            "latest_version": latest.version_id,
            "version_count": len(versions),
            "latest_quality": latest.quality_metrics.overall_score,
            "active_quality": active_version.quality_metrics.overall_score if active_version else None,
            "quality_trend": self._calculate_quality_trend(versions),
            "generation_methods": list(set(v.generation_method.value for v in versions)),
        }
    
    def list_versions(self, platform: str) -> List[OntologyVersion]:
        """
        List all versions for platform.
        
        Args:
            platform: Platform name
        
        Returns:
            List of versions (sorted by creation time)
        """
        return self._versions.get(platform, [])
    
    def get_version(self, platform: str, version_id: str) -> Optional[OntologyVersion]:
        """
        Get specific version metadata.
        
        Args:
            platform: Platform name
            version_id: Version ID
        
        Returns:
            OntologyVersion or None
        """
        return self._find_version(platform, version_id)
    
    def compare_versions(
        self,
        platform: str,
        version_a: str,
        version_b: str
    ) -> Dict[str, Any]:
        """
        Compare two versions.
        
        Args:
            platform: Platform name
            version_a: First version ID
            version_b: Second version ID
        
        Returns:
            Comparison results
        """
        va = self._find_version(platform, version_a)
        vb = self._find_version(platform, version_b)
        
        if not va or not vb:
            return {"error": "One or both versions not found"}
        
        return {
            "platform": platform,
            "version_a": version_a,
            "version_b": version_b,
            "quality_diff": vb.quality_metrics.overall_score - va.quality_metrics.overall_score,
            "concept_count_diff": vb.quality_metrics.concept_count - va.quality_metrics.concept_count,
            "generation_methods": [va.generation_method.value, vb.generation_method.value],
            "content_changed": va.content_hash != vb.content_hash,
        }
    
    # Internal methods
    
    def _get_lock(self, platform: str) -> asyncio.Lock:
        """Get or create lock for platform."""
        if platform not in self._locks:
            self._locks[platform] = asyncio.Lock()
        return self._locks[platform]
    
    async def _load_ontology_data(self, platform: str, version_id: str) -> Dict[str, Any]:
        """Load ontology data from file."""
        version = self._find_version(platform, version_id)
        if not version or not version.file_path:
            raise ValueError(f"Version file not found: {platform} {version_id}")
        
        with open(version.file_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def _validate_ontology(self, ontology: Dict[str, Any]) -> bool:
        """Validate ontology structure."""
        required_keys = ['version', 'platform']
        # 'concepts' is optional (might be empty)
        return all(key in ontology for key in required_keys)
    
    def _find_version(self, platform: str, version_id: Optional[str]) -> Optional[OntologyVersion]:
        """Find version by ID."""
        if not version_id:
            return None
        versions = self._versions.get(platform, [])
        return next((v for v in versions if v.version_id == version_id), None)
    
    def _get_latest_version_id(self, platform: str) -> Optional[str]:
        """Get latest version ID for platform."""
        versions = self._versions.get(platform, [])
        return versions[-1].version_id if versions else None
    
    def _hash_ontology(self, ontology_data: Dict[str, Any]) -> str:
        """Calculate ontology hash."""
        # Remove timestamp/volatile fields before hashing
        data_copy = dict(ontology_data)
        data_copy.pop('generated_at', None)
        data_copy.pop('last_updated', None)
        
        content = yaml.dump(data_copy, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def _is_duplicate(self, platform: str, content_hash: str) -> bool:
        """Check if ontology is duplicate."""
        versions = self._versions.get(platform, [])
        return any(v.content_hash == content_hash for v in versions)
    
    def _calculate_quality(self, ontology_data: Dict[str, Any]) -> QualityMetrics:
        """
        Calculate quality metrics for ontology.
        
        This is a simplified version. Can be enhanced with more sophisticated metrics.
        """
        concepts = ontology_data.get('concepts', {})
        concept_count = len(concepts)
        
        if concept_count == 0:
            return QualityMetrics(
                overall_score=0.0,
                concept_count=0,
                coverage_score=0.0,
                consistency_score=0.0,
                completeness_score=0.0,
            )
        
        # Calculate metrics
        relationships_count = 0
        attributes_count = 0
        missing_fields = []
        
        for concept_id, concept in concepts.items():
            if 'related_concepts' in concept:
                relationships_count += len(concept['related_concepts'])
            if 'attributes' in concept:
                attributes_count += len(concept['attributes'])
            
            # Check required fields
            if 'label' not in concept:
                missing_fields.append(f"{concept_id}: missing label")
        
        # Simple scoring
        coverage_score = min(1.0, concept_count / 100)  # Assume 100 concepts is good coverage
        consistency_score = 1.0 if not missing_fields else 0.8
        completeness_score = min(1.0, (relationships_count + attributes_count) / (concept_count * 2))
        
        overall_score = (coverage_score + consistency_score + completeness_score) / 3
        
        return QualityMetrics(
            overall_score=overall_score,
            concept_count=concept_count,
            coverage_score=coverage_score,
            consistency_score=consistency_score,
            completeness_score=completeness_score,
            relationships_count=relationships_count,
            attributes_count=attributes_count,
            missing_fields=missing_fields[:10],  # Limit to 10
        )
    
    def _should_auto_promote(self, quality_metrics: QualityMetrics) -> bool:
        """Check if version should be auto-promoted."""
        if self.promotion_strategy == PromotionStrategy.MANUAL:
            return False
        elif self.promotion_strategy == PromotionStrategy.AUTO_ALWAYS:
            return True
        elif self.promotion_strategy == PromotionStrategy.AUTO_QUALITY:
            return quality_metrics.overall_score >= self.auto_promote_threshold
        return False
    
    def _calculate_quality_trend(self, versions: List[OntologyVersion]) -> str:
        """Calculate quality trend."""
        if len(versions) < 2:
            return "stable"
        
        recent_scores = [v.quality_metrics.overall_score for v in versions[-5:]]
        if recent_scores[-1] > recent_scores[0] + 0.05:
            return "improving"
        elif recent_scores[-1] < recent_scores[0] - 0.05:
            return "declining"
        return "stable"
    
    def _load_versions(self):
        """Load version history from disk."""
        if not self.versions_dir.exists():
            return
        
        for platform_dir in self.versions_dir.iterdir():
            if platform_dir.is_dir():
                platform = platform_dir.name
                
                for version_file in sorted(platform_dir.glob("v*.yml")):
                    try:
                        version_id = version_file.stem
                        
                        # Load metadata if exists
                        meta_file = self.metadata_dir / platform / f"{version_id}.json"
                        if meta_file.exists():
                            # Load from metadata (future enhancement)
                            pass
                        
                        # For now, create minimal version object
                        # Full implementation would load from metadata
                        
                    except Exception as e:
                        logger.warning(f"Failed to load version {version_file}: {e}")
        
        # Load active versions
        self._load_active_versions()
    
    def _save_version_metadata(self, version: OntologyVersion):
        """Save version metadata to disk."""
        meta_file = self.metadata_dir / version.platform / f"{version.version_id}.json"
        meta_file.parent.mkdir(parents=True, exist_ok=True)
        
        import json
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(version.to_dict(), f, indent=2)
    
    def _save_active_versions(self):
        """Save active versions mapping."""
        import json
        active_file = self.metadata_dir / "active_versions.json"
        with open(active_file, 'w', encoding='utf-8') as f:
            json.dump(self._active_versions, f, indent=2)
    
    def _load_active_versions(self):
        """Load active versions mapping."""
        import json
        active_file = self.metadata_dir / "active_versions.json"
        if active_file.exists():
            with open(active_file, 'r', encoding='utf-8') as f:
                self._active_versions = json.load(f)


# Global instance
_manager: Optional[OntologyManager] = None


def get_ontology_manager(ontology_dir: Optional[Path] = None) -> OntologyManager:
    """
    Get global ontology manager instance.
    
    Args:
        ontology_dir: Directory for ontologies (uses config if not provided)
    
    Returns:
        Singleton OntologyManager instance
    """
    global _manager
    
    if _manager is None:
        if ontology_dir is None:
            # Import here to avoid circular dependency
            from ....config import get_settings
            settings = get_settings()
            ontology_dir = Path(settings.ontology_dir)
        
        _manager = OntologyManager(ontology_dir)
    
    return _manager


def reset_ontology_manager():
    """Reset manager (for testing)."""
    global _manager
    _manager = None


__all__ = [
    "OntologyManager",
    "OntologyVersion",
    "QualityMetrics",
    "GenerationMethod",
    "PromotionStrategy",
    "get_ontology_manager",
    "reset_ontology_manager",
]
