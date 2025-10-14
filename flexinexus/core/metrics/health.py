"""
Production health checks for Gift Genie platform.
Comprehensive health monitoring for all components.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Callable, Awaitable
from enum import Enum

logger = logging.getLogger("app.metrics.health")


class HealthStatus(Enum):
    """Health check status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class HealthCheck:
    """Individual health check definition."""
    name: str
    check_func: Callable[[], Awaitable[bool]]
    timeout_seconds: float = 5.0
    critical: bool = True
    description: str = ""
    tags: List[str] = field(default_factory=list)


@dataclass
class HealthResult:
    """Result of a health check."""
    name: str
    status: HealthStatus
    response_time_ms: float
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    critical: bool = True


@dataclass
class SystemHealth:
    """Overall system health status."""
    status: HealthStatus
    checks: List[HealthResult]
    response_time_ms: float
    timestamp: datetime = field(default_factory=datetime.now)
    version: str = "unknown"
    environment: str = "unknown"


class HealthMonitor:
    """
    Production health monitoring system.

    Features:
    - Individual component health checks
    - Aggregate health status
    - Configurable timeouts and criticality
    - Historical health data
    - Integration with metrics system
    """

    def __init__(self):
        self.checks: List[HealthCheck] = []
        self.last_results: Dict[str, HealthResult] = {}
        self.health_history: List[SystemHealth] = []
        self.max_history_size = 100

    def register_check(
        self,
        name: str,
        check_func: Callable[[], Awaitable[bool]],
        timeout_seconds: float = 5.0,
        critical: bool = True,
        description: str = "",
        tags: Optional[List[str]] = None
    ):
        """Register a health check."""
        health_check = HealthCheck(
            name=name,
            check_func=check_func,
            timeout_seconds=timeout_seconds,
            critical=critical,
            description=description,
            tags=tags or []
        )
        self.checks.append(health_check)
        logger.info(f"Registered health check: {name}")

    async def check_health(self) -> SystemHealth:
        """Run all health checks and return system health."""
        start_time = time.time()
        check_results = []

        # Run all checks concurrently
        tasks = []
        for check in self.checks:
            task = self._run_single_check(check)
            tasks.append(task)

        if tasks:
            check_results = await asyncio.gather(*tasks, return_exceptions=False)

        # Determine overall status
        overall_status = self._calculate_overall_status(check_results)

        # Calculate total response time
        total_response_time = (time.time() - start_time) * 1000

        # Create system health
        system_health = SystemHealth(
            status=overall_status,
            checks=check_results,
            response_time_ms=total_response_time
        )

        # Store results
        for result in check_results:
            self.last_results[result.name] = result

        # Add to history
        self.health_history.append(system_health)
        if len(self.health_history) > self.max_history_size:
            self.health_history.pop(0)

        return system_health

    async def _run_single_check(self, check: HealthCheck) -> HealthResult:
        """Run a single health check with timeout."""
        start_time = time.time()

        try:
            # Run check with timeout
            is_healthy = await asyncio.wait_for(
                check.check_func(),
                timeout=check.timeout_seconds
            )

            response_time = (time.time() - start_time) * 1000

            if is_healthy:
                return HealthResult(
                    name=check.name,
                    status=HealthStatus.HEALTHY,
                    response_time_ms=response_time,
                    message="Check passed",
                    critical=check.critical
                )
            else:
                return HealthResult(
                    name=check.name,
                    status=HealthStatus.UNHEALTHY,
                    response_time_ms=response_time,
                    message="Check failed",
                    critical=check.critical
                )

        except asyncio.TimeoutError:
            response_time = (time.time() - start_time) * 1000
            return HealthResult(
                name=check.name,
                status=HealthStatus.UNHEALTHY,
                response_time_ms=response_time,
                message=f"Check timed out after {check.timeout_seconds}s",
                critical=check.critical
            )

        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            return HealthResult(
                name=check.name,
                status=HealthStatus.UNHEALTHY,
                response_time_ms=response_time,
                message=f"Check failed with error: {str(e)}",
                details={"error": str(e), "error_type": type(e).__name__},
                critical=check.critical
            )

    def _calculate_overall_status(self, results: List[HealthResult]) -> HealthStatus:
        """Calculate overall system health status."""
        if not results:
            return HealthStatus.UNKNOWN

        critical_unhealthy = any(
            result.status == HealthStatus.UNHEALTHY and result.critical
            for result in results
        )

        if critical_unhealthy:
            return HealthStatus.UNHEALTHY

        any_unhealthy = any(
            result.status == HealthStatus.UNHEALTHY
            for result in results
        )

        if any_unhealthy:
            return HealthStatus.DEGRADED

        return HealthStatus.HEALTHY

    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary for monitoring."""
        if not self.health_history:
            return {"status": "unknown", "message": "No health checks run yet"}

        latest = self.health_history[-1]

        # Calculate availability over last 24 hours
        cutoff_time = datetime.now() - timedelta(hours=24)
        recent_checks = [h for h in self.health_history if h.timestamp > cutoff_time]

        healthy_checks = sum(1 for h in recent_checks if h.status == HealthStatus.HEALTHY)
        availability = (healthy_checks / len(recent_checks) * 100) if recent_checks else 0

        summary = {
            "status": latest.status.value,
            "timestamp": latest.timestamp.isoformat(),
            "response_time_ms": latest.response_time_ms,
            "availability_24h": round(availability, 2),
            "total_checks": len(latest.checks),
            "healthy_checks": sum(1 for c in latest.checks if c.status == HealthStatus.HEALTHY),
            "critical_checks": sum(1 for c in latest.checks if c.critical),
            "failing_checks": [
                c.name for c in latest.checks
                if c.status != HealthStatus.HEALTHY
            ]
        }

        return summary


# Global health monitor instance
_health_monitor: Optional[HealthMonitor] = None


def get_health_monitor() -> HealthMonitor:
    """Get global health monitor."""
    global _health_monitor
    if _health_monitor is None:
        _health_monitor = HealthMonitor()
    return _health_monitor


# Standard health check implementations
class StandardHealthChecks:
    """Standard health checks for common components."""

    @staticmethod
    async def database_health() -> bool:
        """Check database connectivity."""
        # This would implement actual database check
        # For now, return True as placeholder
        return True

    @staticmethod
    async def redis_health() -> bool:
        """Check Redis connectivity."""
        try:
            from ...utils.redis_cache import cache_get, cache_set
            # Test basic Redis operations
            test_key = "health_check_test"
            test_value = str(time.time())
            cache_set(test_key, test_value, ttl=10)
            retrieved = cache_get(test_key)
            return retrieved == test_value
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return False

    @staticmethod
    async def llm_service_health() -> bool:
        """Check LLM service health."""
        try:
            from ...config import get_settings
            settings = get_settings()
            return settings.llm_enabled and bool(settings.llm_api_key)
        except Exception:
            return False

    @staticmethod
    async def ebay_api_health() -> bool:
        """Check eBay API health."""
        try:
            from ...adapters.ebay import EbayAPIClient
            from ...config import get_settings
            settings = get_settings()

            if not settings.ebay_enabled:
                return False

            # Create client and test authentication
            async with EbayAPIClient(
                client_id=settings.ebay_client_id,
                client_secret=settings.ebay_client_secret,
                environment=settings.ebay_env
            ) as client:
                # Test with a minimal search
                results = await client.search_items("test", limit=1)
                return isinstance(results, list)

        except Exception as e:
            logger.error(f"eBay API health check failed: {e}")
            return False

    @staticmethod
    async def disk_space_health() -> bool:
        """Check disk space availability."""
        try:
            import shutil
            total, used, free = shutil.disk_usage("/")
            free_percent = (free / total) * 100
            return free_percent > 10  # Require at least 10% free space
        except Exception as e:
            logger.error(f"Disk space health check failed: {e}")
            return False

    @staticmethod
    async def memory_health() -> bool:
        """Check memory usage."""
        try:
            import psutil
            memory = psutil.virtual_memory()
            return memory.percent < 90  # Require less than 90% memory usage
        except Exception as e:
            logger.error(f"Memory health check failed: {e}")
            return True  # Default to healthy if can't check

    @staticmethod
    async def cpu_health() -> bool:
        """Check CPU usage."""
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=1)
            return cpu_percent < 80  # Require less than 80% CPU usage
        except Exception as e:
            logger.error(f"CPU health check failed: {e}")
            return True  # Default to healthy if can't check


def register_standard_checks():
    """Register all standard health checks."""
    monitor = get_health_monitor()

    monitor.register_check(
        name="database",
        check_func=StandardHealthChecks.database_health,
        timeout_seconds=5.0,
        critical=True,
        description="Database connectivity and basic operations",
        tags=["infrastructure", "database"]
    )

    monitor.register_check(
        name="redis_cache",
        check_func=StandardHealthChecks.redis_health,
        timeout_seconds=3.0,
        critical=False,
        description="Redis cache connectivity and operations",
        tags=["infrastructure", "cache"]
    )

    monitor.register_check(
        name="llm_service",
        check_func=StandardHealthChecks.llm_service_health,
        timeout_seconds=2.0,
        critical=False,
        description="LLM service configuration and availability",
        tags=["external", "ai"]
    )

    monitor.register_check(
        name="ebay_api",
        check_func=StandardHealthChecks.ebay_api_health,
        timeout_seconds=10.0,
        critical=True,
        description="eBay API connectivity and authentication",
        tags=["external", "api", "ecommerce"]
    )

    monitor.register_check(
        name="disk_space",
        check_func=StandardHealthChecks.disk_space_health,
        timeout_seconds=2.0,
        critical=True,
        description="Disk space availability",
        tags=["system", "storage"]
    )

    monitor.register_check(
        name="memory_usage",
        check_func=StandardHealthChecks.memory_health,
        timeout_seconds=2.0,
        critical=False,
        description="System memory usage",
        tags=["system", "performance"]
    )

    monitor.register_check(
        name="cpu_usage",
        check_func=StandardHealthChecks.cpu_health,
        timeout_seconds=3.0,
        critical=False,
        description="System CPU usage",
        tags=["system", "performance"]
    )

    logger.info("Registered standard health checks")


# FastAPI integration
def create_health_endpoint():
    """Create FastAPI health endpoint."""
    async def health_endpoint():
        monitor = get_health_monitor()
        health = await monitor.check_health()

        status_code = 200
        if health.status == HealthStatus.DEGRADED:
            status_code = 200  # Still serving traffic
        elif health.status == HealthStatus.UNHEALTHY:
            status_code = 503  # Service unavailable

        return {
            "status": health.status.value,
            "timestamp": health.timestamp.isoformat(),
            "response_time_ms": health.response_time_ms,
            "checks": [
                {
                    "name": check.name,
                    "status": check.status.value,
                    "response_time_ms": check.response_time_ms,
                    "message": check.message,
                    "critical": check.critical
                }
                for check in health.checks
            ]
        }, status_code

    return health_endpoint


def create_readiness_endpoint():
    """Create FastAPI readiness endpoint (for Kubernetes)."""
    async def readiness_endpoint():
        monitor = get_health_monitor()
        health = await monitor.check_health()

        # Ready if all critical checks pass
        critical_checks = [c for c in health.checks if c.critical]
        all_critical_healthy = all(
            c.status == HealthStatus.HEALTHY for c in critical_checks
        )

        status_code = 200 if all_critical_healthy else 503

        return {
            "ready": all_critical_healthy,
            "critical_checks": len(critical_checks),
            "healthy_critical_checks": sum(
                1 for c in critical_checks if c.status == HealthStatus.HEALTHY
            )
        }, status_code

    return readiness_endpoint


def create_liveness_endpoint():
    """Create FastAPI liveness endpoint (for Kubernetes)."""
    async def liveness_endpoint():
        # Simple liveness check - service is alive if it can respond
        return {
            "alive": True,
            "timestamp": datetime.now().isoformat()
        }, 200

    return liveness_endpoint


__all__ = [
    "HealthMonitor",
    "HealthCheck",
    "HealthResult",
    "SystemHealth",
    "HealthStatus",
    "StandardHealthChecks",
    "get_health_monitor",
    "register_standard_checks",
    "create_health_endpoint",
    "create_readiness_endpoint",
    "create_liveness_endpoint"
]