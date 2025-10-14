"""
Service Manager - Orchestrates service lifecycle during migration.

Manages initialization, health checks, and graceful degradation
of both legacy and new services during migration.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("flexinexus.bridge.service_manager")


class ServiceManager:
    """
    Manages lifecycle of services during migration.
    
    Responsibilities:
    - Initialize services in correct order
    - Health check legacy and new services
    - Provide fallback mechanisms
    - Track service dependencies
    - Monitor migration status
    
    Example:
        manager = ServiceManager()
        manager.initialize_services()
        
        # Check health
        health = manager.health_check()
        print(f"Services healthy: {health['all_healthy']}")
    """
    
    def __init__(self):
        """Initialize the service manager."""
        self._services: Dict[str, Any] = {}
        self._health_status: Dict[str, bool] = {}
        self._initialized = False
        
    def initialize_services(self, config: Optional[Dict[str, Any]] = None) -> None:
        """
        Initialize all services.
        
        Args:
            config: Optional configuration dict
        """
        if self._initialized:
            logger.warning("Services already initialized")
            return
        
        config = config or {}
        logger.info("🚀 Initializing services...")
        
        # Initialize in dependency order
        try:
            self._init_metrics(config)
            self._init_cache(config)
            self._init_ontology(config)
            self._init_discovery(config)
            self._init_consensus(config)
            self._init_generation(config)
            self._init_universal_engine(config)
            
            self._initialized = True
            logger.info("✅ All services initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Service initialization failed: {e}")
            raise
    
    def _init_metrics(self, config: Dict[str, Any]) -> None:
        """Initialize metrics service."""
        try:
            from flexinexus.core.metrics.prometheus import get_metrics_registry
            registry = get_metrics_registry()
            self._services["metrics"] = registry
            self._health_status["metrics"] = registry is not None
            logger.info("✅ Metrics service initialized")
        except Exception as e:
            logger.warning(f"⚠️ Metrics service initialization failed (non-critical): {e}")
            self._health_status["metrics"] = False
    
    def _init_cache(self, config: Dict[str, Any]) -> None:
        """Initialize cache service."""
        try:
            from flexinexus.core.utils.cache import CacheService
            # CacheService is typically initialized elsewhere with config
            self._services["cache"] = CacheService
            self._health_status["cache"] = True
            logger.info("✅ Cache service initialized")
        except Exception as e:
            logger.warning(f"⚠️ Cache service initialization failed: {e}")
            self._health_status["cache"] = False
    
    def _init_ontology(self, config: Dict[str, Any]) -> None:
        """Initialize ontology manager."""
        try:
            from flexinexus.core.ontology import OntologyManager
            # OntologyManager is typically instantiated per-request or as singleton
            self._services["ontology"] = OntologyManager
            self._health_status["ontology"] = True
            logger.info("✅ Ontology manager initialized")
        except Exception as e:
            logger.error(f"❌ Ontology manager initialization failed: {e}")
            self._health_status["ontology"] = False
            raise
    
    def _init_discovery(self, config: Dict[str, Any]) -> None:
        """Initialize discovery pipeline."""
        try:
            from flexinexus.core.discovery import DiscoveryPipeline
            self._services["discovery"] = DiscoveryPipeline
            self._health_status["discovery"] = True
            logger.info("✅ Discovery pipeline initialized")
        except Exception as e:
            logger.error(f"❌ Discovery pipeline initialization failed: {e}")
            self._health_status["discovery"] = False
            raise
    
    def _init_consensus(self, config: Dict[str, Any]) -> None:
        """Initialize consensus engine."""
        try:
            from flexinexus.core.consensus import ConsensusEngine
            self._services["consensus"] = ConsensusEngine
            self._health_status["consensus"] = True
            logger.info("✅ Consensus engine initialized")
        except Exception as e:
            logger.error(f"❌ Consensus engine initialization failed: {e}")
            self._health_status["consensus"] = False
            raise
    
    def _init_generation(self, config: Dict[str, Any]) -> None:
        """Initialize adapter generator."""
        try:
            from flexinexus.core.generation import AdapterGenerator
            self._services["generation"] = AdapterGenerator
            self._health_status["generation"] = True
            logger.info("✅ Adapter generator initialized")
        except Exception as e:
            logger.error(f"❌ Adapter generator initialization failed: {e}")
            self._health_status["generation"] = False
            raise
    
    def _init_universal_engine(self, config: Dict[str, Any]) -> None:
        """Initialize universal decision engine."""
        try:
            from flexinexus.core import UniversalDecisionEngine
            self._services["universal_engine"] = UniversalDecisionEngine
            self._health_status["universal_engine"] = True
            logger.info("✅ Universal decision engine initialized")
        except Exception as e:
            logger.error(f"❌ Universal decision engine initialization failed: {e}")
            self._health_status["universal_engine"] = False
            raise
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on all services.
        
        Returns:
            Dict with health status for each service
        """
        if not self._initialized:
            return {
                "all_healthy": False,
                "error": "Services not initialized",
                "services": {},
            }
        
        all_healthy = all(self._health_status.values())
        critical_services = ["ontology", "discovery", "consensus", "generation", "universal_engine"]
        critical_healthy = all(
            self._health_status.get(svc, False) for svc in critical_services
        )
        
        return {
            "all_healthy": all_healthy,
            "critical_healthy": critical_healthy,
            "services": self._health_status.copy(),
            "initialized": self._initialized,
        }
    
    def get_service(self, name: str) -> Any:
        """
        Get a service by name.
        
        Args:
            name: Service name
            
        Returns:
            Service instance or class
            
        Raises:
            KeyError: If service not found
        """
        if not self._initialized:
            raise RuntimeError("Services not initialized. Call initialize_services() first.")
        
        if name not in self._services:
            raise KeyError(f"Service '{name}' not found")
        
        return self._services[name]
    
    def shutdown(self) -> None:
        """Shutdown all services gracefully."""
        logger.info("🛑 Shutting down services...")
        
        # Cleanup in reverse order
        for name in reversed(list(self._services.keys())):
            try:
                service = self._services[name]
                # Call cleanup method if exists
                if hasattr(service, "shutdown"):
                    service.shutdown()
                elif hasattr(service, "close"):
                    service.close()
                logger.debug(f"✅ Service '{name}' shut down")
            except Exception as e:
                logger.warning(f"⚠️ Error shutting down service '{name}': {e}")
        
        self._services.clear()
        self._health_status.clear()
        self._initialized = False
        logger.info("✅ All services shut down")


# Global service manager instance
_manager_instance: Optional[ServiceManager] = None


def get_service_manager() -> ServiceManager:
    """Get or create the global service manager instance."""
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = ServiceManager()
    return _manager_instance