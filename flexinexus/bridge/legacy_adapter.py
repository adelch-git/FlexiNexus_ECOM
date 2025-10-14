"""
Legacy Adapter - Bridge between old curateur-cadeaux and new FlexiNexus.

This adapter provides compatibility layer during migration, allowing:
1. New code to use FlexiNexus services seamlessly
2. Legacy code to gradually adopt new architecture
3. Feature flag based routing
4. Monitoring of migration progress
"""

from __future__ import annotations

import logging
import os
from enum import Enum
from typing import Any, Dict, Optional

logger = logging.getLogger("flexinexus.bridge.legacy_adapter")


class MigrationStatus(str, Enum):
    """Migration status for each component."""
    LEGACY = "legacy"  # Using old code
    BRIDGE = "bridge"  # Using bridge layer
    MIGRATED = "migrated"  # Fully using FlexiNexus
    HYBRID = "hybrid"  # Mixed (feature flags)


class LegacyBridge:
    """
    Bridge adapter for progressive migration.
    
    Provides unified interface to access services, automatically routing
    to either legacy or new implementation based on migration status.
    
    Example:
        bridge = LegacyBridge()
        
        # Get universal engine (auto-routes to best implementation)
        engine = bridge.get_universal_engine()
        
        # Check what's being used
        status = bridge.get_status("universal_engine")
        print(f"Universal Engine: {status}")  # "migrated", "legacy", etc.
    """
    
    def __init__(self, use_feature_flags: bool = True):
        """
        Initialize the bridge.
        
        Args:
            use_feature_flags: If True, use environment variables to control routing
        """
        self.use_feature_flags = use_feature_flags
        self._migration_status: Dict[str, MigrationStatus] = {
            # Core components
            "universal_engine": MigrationStatus.MIGRATED,  # ✅ Already in FlexiNexus
            "discovery": MigrationStatus.MIGRATED,  # ✅ Already in FlexiNexus
            "ontology": MigrationStatus.MIGRATED,  # ✅ Already in FlexiNexus
            "consensus": MigrationStatus.MIGRATED,  # ✅ Already in FlexiNexus
            "generation": MigrationStatus.MIGRATED,  # ✅ Already in FlexiNexus
            "validation": MigrationStatus.HYBRID,  # ⚠️ Exists in both
            
            # API Routes (Phases 2.1-2.4)
            "cognitive_mesh_api": MigrationStatus.MIGRATED,  # ✅ Phase 2.1 DONE
            "universal_api": MigrationStatus.MIGRATED,  # ✅ Phase 2.2 DONE
            "zero_config_api": MigrationStatus.MIGRATED,  # ✅ Phase 2.3 DONE
            "suggestions_api": MigrationStatus.MIGRATED,  # ✅ Phase 2.4 DONE 🎉 ALL MIGRATED!
            
            # Utilities
            "cache": MigrationStatus.HYBRID,  # ⚠️ Exists in both
            "circuit_breaker": MigrationStatus.HYBRID,  # ⚠️ Exists in both
            "metrics": MigrationStatus.MIGRATED,  # ✅ Using FlexiNexus
            
            # Packs
            "ecommerce_pack": MigrationStatus.MIGRATED,  # ✅ Already in FlexiNexus
            "finance_pack": MigrationStatus.LEGACY,  # ⏳ Not yet implemented
            "ads_pack": MigrationStatus.LEGACY,  # ⏳ Not yet implemented
        }
        
        logger.info("🌉 LegacyBridge initialized (Strangler Fig Pattern)")
    
    def get_status(self, component: str) -> MigrationStatus:
        """Get migration status for a component."""
        return self._migration_status.get(component, MigrationStatus.LEGACY)
    
    def get_all_status(self) -> Dict[str, MigrationStatus]:
        """Get migration status for all components."""
        return self._migration_status.copy()
    
    def mark_migrated(self, component: str) -> None:
        """Mark a component as fully migrated."""
        self._migration_status[component] = MigrationStatus.MIGRATED
        logger.info(f"✅ Component '{component}' marked as MIGRATED")
    
    def get_universal_engine(self):
        """
        Get UniversalDecisionEngine instance.
        
        Always returns FlexiNexus version (already migrated).
        """
        try:
            from flexinexus.core import UniversalDecisionEngine
            logger.debug("✅ Using FlexiNexus UniversalDecisionEngine")
            return UniversalDecisionEngine
        except ImportError as e:
            logger.error(f"❌ Failed to import FlexiNexus UniversalDecisionEngine: {e}")
            # Fallback to legacy
            try:
                # Import from legacy path
                import sys
                import os
                legacy_path = os.path.join(
                    os.path.dirname(__file__), 
                    '../../curateur-cadeaux/backend'
                )
                if legacy_path not in sys.path:
                    sys.path.insert(0, legacy_path)
                
                from flexinexus.core.core.universal_engine import UniversalDecisionEngine as LegacyEngine
                logger.warning("⚠️ Fallback to legacy UniversalDecisionEngine")
                return LegacyEngine
            except ImportError as e2:
                logger.error(f"❌ Failed to import legacy engine: {e2}")
                raise ImportError(f"Cannot import UniversalDecisionEngine: {e}, {e2}")
    
    def get_discovery_service(self):
        """
        Get Discovery Service.
        
        Always returns FlexiNexus version (already migrated).
        """
        try:
            from flexinexus.core.discovery import DiscoveryPipeline
            logger.debug("✅ Using FlexiNexus DiscoveryPipeline")
            return DiscoveryPipeline
        except ImportError as e:
            logger.error(f"❌ Failed to import FlexiNexus DiscoveryPipeline: {e}")
            raise
    
    def get_ontology_manager(self):
        """
        Get Ontology Manager.
        
        Always returns FlexiNexus version (already migrated).
        """
        try:
            from flexinexus.core.ontology import OntologyManager
            logger.debug("✅ Using FlexiNexus OntologyManager")
            return OntologyManager
        except ImportError as e:
            logger.error(f"❌ Failed to import FlexiNexus OntologyManager: {e}")
            raise
    
    def get_consensus_engine(self):
        """
        Get Consensus Engine.
        
        Always returns FlexiNexus version (already migrated).
        """
        try:
            from flexinexus.core.consensus import ConsensusEngine
            logger.debug("✅ Using FlexiNexus ConsensusEngine")
            return ConsensusEngine
        except ImportError as e:
            logger.error(f"❌ Failed to import FlexiNexus ConsensusEngine: {e}")
            raise
    
    def get_adapter_generator(self):
        """
        Get Adapter Generator.
        
        Always returns FlexiNexus version (already migrated).
        """
        try:
            from flexinexus.core.generation import AdapterGenerator
            logger.debug("✅ Using FlexiNexus AdapterGenerator")
            return AdapterGenerator
        except ImportError as e:
            logger.error(f"❌ Failed to import FlexiNexus AdapterGenerator: {e}")
            raise
    
    def get_cache_service(self):
        """
        Get Cache Service.
        
        HYBRID: Uses FlexiNexus version with legacy fallback.
        """
        # Try FlexiNexus first
        try:
            from flexinexus.core.utils.cache import CacheService
            logger.debug("✅ Using FlexiNexus CacheService")
            return CacheService
        except ImportError:
            pass
        
        # Fallback to legacy
        try:
            from flexinexus.core.utils.redis_cache import RedisCache
            logger.debug("⚠️ Using FlexiNexus RedisCache (fallback)")
            return RedisCache
        except ImportError as e:
            logger.error(f"❌ Failed to import cache service: {e}")
            raise
    
    def get_metrics_registry(self):
        """
        Get Metrics Registry.
        
        Always returns FlexiNexus version (already migrated).
        """
        try:
            from flexinexus.core.metrics.prometheus import get_metrics_registry
            logger.debug("✅ Using FlexiNexus MetricsRegistry")
            return get_metrics_registry()
        except ImportError as e:
            logger.error(f"❌ Failed to import FlexiNexus metrics: {e}")
            # Return None if metrics not available (non-critical)
            return None
    
    def get_ecommerce_pack(self):
        """
        Get E-commerce Pack.
        
        Always returns FlexiNexus version (already migrated).
        """
        try:
            from flexinexus.packs.ecommerce import ECOMMERCE_ONTOLOGY
            logger.debug("✅ Using FlexiNexus E-commerce Pack")
            return ECOMMERCE_ONTOLOGY
        except ImportError as e:
            logger.error(f"❌ Failed to import FlexiNexus E-commerce Pack: {e}")
            raise
    
    def should_use_flexinexus(self, component: str) -> bool:
        """
        Check if we should use FlexiNexus for this component.
        
        Args:
            component: Component name (e.g., "universal_engine")
            
        Returns:
            True if should use FlexiNexus, False for legacy
        """
        status = self.get_status(component)
        
        # Always use FlexiNexus for migrated components
        if status == MigrationStatus.MIGRATED:
            return True
        
        # For hybrid, check feature flags
        if status == MigrationStatus.HYBRID and self.use_feature_flags:
            env_var = f"FLEXINEXUS_USE_{component.upper()}"
            use_new = os.getenv(env_var, "true").lower() == "true"
            return use_new
        
        # For bridge, always use FlexiNexus
        if status == MigrationStatus.BRIDGE:
            return True
        
        # Default: use legacy
        return False
    
    def get_migration_progress(self) -> Dict[str, Any]:
        """
        Get overall migration progress.
        
        Returns:
            Dict with progress statistics
        """
        statuses = list(self._migration_status.values())
        total = len(statuses)
        
        migrated = sum(1 for s in statuses if s == MigrationStatus.MIGRATED)
        bridge = sum(1 for s in statuses if s == MigrationStatus.BRIDGE)
        hybrid = sum(1 for s in statuses if s == MigrationStatus.HYBRID)
        legacy = sum(1 for s in statuses if s == MigrationStatus.LEGACY)
        
        progress_pct = ((migrated + bridge * 0.5) / total) * 100 if total > 0 else 0
        
        return {
            "total_components": total,
            "migrated": migrated,
            "bridge": bridge,
            "hybrid": hybrid,
            "legacy": legacy,
            "progress_percentage": round(progress_pct, 1),
            "status": "excellent" if progress_pct >= 80 else "good" if progress_pct >= 60 else "in_progress",
            "components": self._migration_status,
        }


# Global bridge instance
_bridge_instance: Optional[LegacyBridge] = None


def get_bridge() -> LegacyBridge:
    """Get or create the global bridge instance."""
    global _bridge_instance
    if _bridge_instance is None:
        _bridge_instance = LegacyBridge()
    return _bridge_instance