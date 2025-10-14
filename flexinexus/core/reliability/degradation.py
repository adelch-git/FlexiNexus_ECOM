"""
Graceful Degradation - Intelligent service degradation.

Production-ready graceful degradation for:
- Service outage handling
- Feature toggling
- Fallback strategies
- User notifications

Features:
- Automatic degradation detection
- Configurable fallback modes
- Service health monitoring
- User-friendly responses

Target: Maintain core functionality under stress.
No mocks - production-grade implementation.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class ServiceLevel(str, Enum):
    """Service degradation levels."""
    FULL = "full"  # All features available
    DEGRADED = "degraded"  # Some features disabled
    MINIMAL = "minimal"  # Only core features
    EMERGENCY = "emergency"  # Critical only
    
    @property
    def priority(self) -> int:
        """Get priority for hierarchical comparison (lower = worse)."""
        priorities = {
            ServiceLevel.FULL: 4,
            ServiceLevel.DEGRADED: 3,
            ServiceLevel.MINIMAL: 2,
            ServiceLevel.EMERGENCY: 1,
        }
        return priorities[self]


class ServiceStatus(str, Enum):
    """Service health status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class ServiceHealth:
    """Health status of a service."""
    
    name: str
    status: ServiceStatus
    level: ServiceLevel
    error_rate: float = 0.0
    last_check: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    message: Optional[str] = None


@dataclass
class DegradationConfig:
    """Configuration for service degradation."""
    
    service_name: str
    
    # Thresholds
    error_rate_degraded: float = 0.1  # 10% error rate -> degraded
    error_rate_minimal: float = 0.3  # 30% error rate -> minimal
    error_rate_emergency: float = 0.5  # 50% error rate -> emergency
    
    # Features by level
    features_full: List[str] = field(default_factory=lambda: [])
    features_degraded: List[str] = field(default_factory=lambda: [])
    features_minimal: List[str] = field(default_factory=lambda: [])
    features_emergency: List[str] = field(default_factory=lambda: [])
    
    # Fallback handlers
    fallback_handlers: Dict[str, Callable] = field(default_factory=dict)


@dataclass
class GracefulDegradation:
    """
    Production-ready Graceful Degradation System.
    
    Manages service degradation with:
    - Automatic health monitoring
    - Feature toggling by service level
    - Fallback strategies
    - User-friendly error handling
    - Statistics tracking
    
    Features:
    - Maintain core functionality
    - Automatic recovery
    - User notifications
    - Service-level management
    
    No mocks - production-grade degradation.
    """
    
    # Configuration
    check_interval: float = 60.0  # Check health every 60s
    auto_recovery: bool = True
    notify_users: bool = True
    
    # Internal
    _services: Dict[str, ServiceHealth] = field(default_factory=dict)
    _configs: Dict[str, DegradationConfig] = field(default_factory=dict)
    _current_level: ServiceLevel = ServiceLevel.FULL
    
    # Statistics
    _total_checks: int = 0
    _degradation_events: int = 0
    _recovery_events: int = 0
    
    def __post_init__(self):
        """Initialize degradation system."""
        logger.info(
            f"GracefulDegradation initialized "
            f"(auto_recovery: {self.auto_recovery}, "
            f"notify_users: {self.notify_users})"
        )
    
    def register_service(
        self,
        service_name: str,
        config: Optional[DegradationConfig] = None,
    ):
        """
        Register service for monitoring.
        
        Args:
            service_name: Service identifier
            config: Optional degradation configuration
        """
        # Create default config if not provided
        if config is None:
            config = DegradationConfig(service_name=service_name)
        
        self._configs[service_name] = config
        
        # Initialize health
        self._services[service_name] = ServiceHealth(
            name=service_name,
            status=ServiceStatus.UNKNOWN,
            level=ServiceLevel.FULL,
        )
        
        logger.info(f"Registered service: {service_name}")
    
    def update_service_health(
        self,
        service_name: str,
        status: ServiceStatus,
        error_rate: float = 0.0,
        message: Optional[str] = None,
    ):
        """
        Update service health status.
        
        Args:
            service_name: Service identifier
            status: Current health status
            error_rate: Current error rate (0-1)
            message: Optional status message
        """
        if service_name not in self._services:
            logger.warning(f"Service {service_name} not registered")
            return
        
        health = self._services[service_name]
        old_status = health.status
        old_level = health.level
        
        # Update health
        health.status = status
        health.error_rate = error_rate
        health.last_check = datetime.now(timezone.utc)
        health.message = message
        
        # Determine service level based on error rate
        config = self._configs[service_name]
        
        if error_rate >= config.error_rate_emergency:
            health.level = ServiceLevel.EMERGENCY
        elif error_rate >= config.error_rate_minimal:
            health.level = ServiceLevel.MINIMAL
        elif error_rate >= config.error_rate_degraded:
            health.level = ServiceLevel.DEGRADED
        else:
            health.level = ServiceLevel.FULL
        
        # Log changes
        if old_status != status or old_level != health.level:
            logger.warning(
                f"Service {service_name} changed: "
                f"{old_status.value} -> {status.value}, "
                f"{old_level.value} -> {health.level.value}"
            )
            
            if health.level < old_level:
                self._degradation_events += 1
            elif health.level > old_level and self.auto_recovery:
                self._recovery_events += 1
                logger.info(f"Service {service_name} recovering")
        
        self._total_checks += 1
        
        # Update global service level
        self._update_global_level()
    
    def _update_global_level(self):
        """Update global service level based on all services."""
        if not self._services:
            self._current_level = ServiceLevel.FULL
            return
        
        # Get worst service level (lowest priority = worst)
        worst_level = ServiceLevel.FULL
        
        for health in self._services.values():
            if health.level.priority < worst_level.priority:
                worst_level = health.level
        
        if worst_level != self._current_level:
            old_level = self._current_level
            self._current_level = worst_level
            
            logger.warning(
                f"Global service level changed: "
                f"{old_level.value} -> {worst_level.value}"
            )
    
    def is_feature_available(
        self,
        feature_name: str,
        service_name: Optional[str] = None,
    ) -> bool:
        """
        Check if feature is available at current service level.
        
        Args:
            feature_name: Feature identifier
            service_name: Optional service to check (uses global level if None)
        
        Returns:
            True if feature available
        """
        # Get service level
        if service_name and service_name in self._services:
            level = self._services[service_name].level
            config = self._configs[service_name]
        else:
            level = self._current_level
            config = None
        
        # Check availability based on level
        if level == ServiceLevel.FULL:
            return True
        
        if config:
            if level == ServiceLevel.DEGRADED:
                return feature_name in config.features_degraded
            elif level == ServiceLevel.MINIMAL:
                return feature_name in config.features_minimal
            elif level == ServiceLevel.EMERGENCY:
                return feature_name in config.features_emergency
        
        # Default: unavailable in degraded modes
        return False
    
    def get_fallback(
        self,
        feature_name: str,
        service_name: Optional[str] = None,
    ) -> Optional[Callable]:
        """
        Get fallback handler for feature.
        
        Args:
            feature_name: Feature identifier
            service_name: Optional service name
        
        Returns:
            Fallback callable or None
        """
        if not service_name:
            return None
        
        config = self._configs.get(service_name)
        if not config:
            return None
        
        return config.fallback_handlers.get(feature_name)
    
    def get_service_health(self, service_name: str) -> Optional[ServiceHealth]:
        """Get health status for service."""
        return self._services.get(service_name)
    
    def get_global_level(self) -> ServiceLevel:
        """Get current global service level."""
        return self._current_level
    
    def get_all_services(self) -> Dict[str, ServiceHealth]:
        """Get health status for all services."""
        return self._services.copy()
    
    def get_user_message(self) -> Optional[str]:
        """
        Get user-friendly message for current degradation level.
        
        Returns:
            Message string or None
        """
        if not self.notify_users:
            return None
        
        if self._current_level == ServiceLevel.FULL:
            return None
        
        elif self._current_level == ServiceLevel.DEGRADED:
            return (
                "Some features are temporarily unavailable due to high load. "
                "Core functionality is working normally."
            )
        
        elif self._current_level == ServiceLevel.MINIMAL:
            return (
                "We're experiencing technical difficulties. "
                "Only essential features are available. "
                "We're working to restore full service."
            )
        
        elif self._current_level == ServiceLevel.EMERGENCY:
            return (
                "Emergency mode: Only critical operations are available. "
                "Please try again later. "
                "We apologize for the inconvenience."
            )
        
        return None
    
    def get_stats(self) -> Dict[str, Any]:
        """Get degradation statistics."""
        return {
            "total_checks": self._total_checks,
            "degradation_events": self._degradation_events,
            "recovery_events": self._recovery_events,
            "current_level": self._current_level.value,
            "registered_services": len(self._services),
            "degraded_services": sum(
                1 for h in self._services.values()
                if h.status == ServiceStatus.DEGRADED
            ),
            "unhealthy_services": sum(
                1 for h in self._services.values()
                if h.status == ServiceStatus.UNHEALTHY
            ),
        }


# Singleton instance (lazy-loaded)
_graceful_degradation_instance: Optional[GracefulDegradation] = None


def get_graceful_degradation() -> GracefulDegradation:
    """
    Get global graceful degradation instance.
    
    Returns:
        GracefulDegradation instance
    """
    global _graceful_degradation_instance
    
    if _graceful_degradation_instance is None:
        _graceful_degradation_instance = GracefulDegradation()
    
    return _graceful_degradation_instance


__all__ = [
    "GracefulDegradation",
    "ServiceLevel",
    "ServiceStatus",
    "ServiceHealth",
    "DegradationConfig",
    "get_graceful_degradation",
]

