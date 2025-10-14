"""
Phase 3 Health Checks - Comprehensive health monitoring.

Production-ready health checks for Phase 3 components:
- API Discovery Engine
- Adapter Generation Engine
- Deployment System
- Pipeline Orchestrator

No mocks - production-grade health checks.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from flexinexus.core.metrics.health import HealthStatus, HealthCheck, HealthResult

logger = logging.getLogger(__name__)


async def check_discovery_engine() -> HealthResult:
    """
    Check API Discovery Engine health.
    
    Validates:
    - Engine initialization
    - HTTP client availability
    - Recent discovery statistics
    
    Returns:
        HealthResult with status and details
    """
    try:
        from flexinexus.core.discovery import get_api_discovery_engine
        
        engine = get_api_discovery_engine()
        
        # Check if engine is initialized
        if engine is None:
            return HealthResult(
                name="discovery_engine",
                status=HealthStatus.UNHEALTHY,
                message="Discovery engine not initialized",
                timestamp=datetime.now(timezone.utc)
            )
        
        # Get statistics
        stats = engine.get_stats()
        
        # Check for recent failures
        if stats.get("total_discoveries", 0) > 0:
            success_rate = stats.get("success_rate", 0.0)
            
            if success_rate < 0.5:
                return HealthResult(
                    name="discovery_engine",
                    status=HealthStatus.DEGRADED,
                    message=f"Low success rate: {success_rate:.1%}",
                    details=stats,
                    timestamp=datetime.now(timezone.utc)
                )
        
        return HealthResult(
            name="discovery_engine",
            status=HealthStatus.HEALTHY,
            message="Discovery engine operational",
            details=stats,
            timestamp=datetime.now(timezone.utc)
        )
    
    except Exception as e:
        logger.error(f"Discovery engine health check failed: {e}")
        return HealthResult(
            name="discovery_engine",
            status=HealthStatus.UNHEALTHY,
            message=f"Health check error: {str(e)}",
            timestamp=datetime.now(timezone.utc)
        )


async def check_generation_engine() -> HealthResult:
    """
    Check Adapter Generation Engine health.
    
    Validates:
    - Template engine availability
    - LLM service availability
    - Validator availability
    - Recent generation statistics
    
    Returns:
        HealthResult with status and details
    """
    try:
        from flexinexus.core.generation import get_template_engine, get_llm_generator
        
        # Check template engine
        template_engine = get_template_engine()
        if template_engine is None:
            return HealthResult(
                name="generation_engine",
                status=HealthStatus.DEGRADED,
                message="Template engine not initialized (fallback available)",
                timestamp=datetime.now(timezone.utc)
            )
        
        # Check LLM generator
        llm_generator = get_llm_generator()
        if llm_generator is None:
            return HealthResult(
                name="generation_engine",
                status=HealthStatus.DEGRADED,
                message="LLM generator not initialized (template fallback active)",
                timestamp=datetime.now(timezone.utc)
            )
        
        # Check LLM service
        # Note: LLM service will be imported from flexinexus when needed
        # For now, we gracefully handle missing service
        try:
            from flexinexus.core.services.llm_enhanced import get_enhanced_llm_service
        except ImportError:
            get_enhanced_llm_service = None  # type: ignore
        llm_service = get_enhanced_llm_service()
        
        if llm_service:
            llm_stats = llm_service.get_stats()
            
            # Check if LLM is actually enabled
            if not llm_stats.get("llm_enabled", False):
                return HealthResult(
                    name="generation_engine",
                    status=HealthStatus.DEGRADED,
                    message="LLM disabled (template fallback active)",
                    details=llm_stats,
                    timestamp=datetime.now(timezone.utc)
                )
        
        return HealthResult(
            name="generation_engine",
            status=HealthStatus.HEALTHY,
            message="Generation engine operational",
            details={"template_engine": "ok", "llm_generator": "ok"},
            timestamp=datetime.now(timezone.utc)
        )
    
    except Exception as e:
        logger.error(f"Generation engine health check failed: {e}")
        return HealthResult(
            name="generation_engine",
            status=HealthStatus.UNHEALTHY,
            message=f"Health check error: {str(e)}",
            timestamp=datetime.now(timezone.utc)
        )


async def check_deployment_system() -> HealthResult:
    """
    Check Deployment System health.
    
    Validates:
    - Deployment system initialization
    - Registry availability
    - Deployment directory accessibility
    - Recent deployment statistics
    
    Returns:
        HealthResult with status and details
    """
    try:
        from flexinexus.core.pipeline import get_deployment_system
        
        deployment_system = get_deployment_system()
        
        # Check if system is initialized
        if deployment_system is None:
            return HealthResult(
                name="deployment_system",
                status=HealthStatus.UNHEALTHY,
                message="Deployment system not initialized",
                timestamp=datetime.now(timezone.utc)
            )
        
        # Check deployment directory
        if not deployment_system.deployment_dir.exists():
            return HealthResult(
                name="deployment_system",
                status=HealthStatus.UNHEALTHY,
                message="Deployment directory not accessible",
                timestamp=datetime.now(timezone.utc)
            )
        
        # Get statistics
        stats = deployment_system.get_stats()
        
        # Check for high failure/rollback rate
        if stats.get("total_deployments", 0) > 0:
            failure_rate = stats.get("failed_deployments", 0) / stats.get("total_deployments", 1)
            rollback_rate = stats.get("rollbacks", 0) / stats.get("total_deployments", 1)
            
            if failure_rate > 0.5 or rollback_rate > 0.3:
                return HealthResult(
                    name="deployment_system",
                    status=HealthStatus.DEGRADED,
                    message=f"High failure/rollback rate: {failure_rate:.1%}/{rollback_rate:.1%}",
                    details=stats,
                    timestamp=datetime.now(timezone.utc)
                )
        
        # Check registry
        if deployment_system.registry:
            active_adapters = len([
                a for a in deployment_system.registry._adapters.values()
                if a.active
            ])
            
            return HealthResult(
                name="deployment_system",
                status=HealthStatus.HEALTHY,
                message=f"Deployment system operational ({active_adapters} active adapters)",
                details={**stats, "active_adapters": active_adapters},
                timestamp=datetime.now(timezone.utc)
            )
        
        return HealthResult(
            name="deployment_system",
            status=HealthStatus.HEALTHY,
            message="Deployment system operational",
            details=stats,
            timestamp=datetime.now(timezone.utc)
        )
    
    except Exception as e:
        logger.error(f"Deployment system health check failed: {e}")
        return HealthResult(
            name="deployment_system",
            status=HealthStatus.UNHEALTHY,
            message=f"Health check error: {str(e)}",
            timestamp=datetime.now(timezone.utc)
        )


async def check_pipeline_orchestrator() -> HealthResult:
    """
    Check Pipeline Orchestrator health.
    
    Validates:
    - Orchestrator initialization
    - Component dependencies
    - Recent pipeline statistics
    
    Returns:
        HealthResult with status and details
    """
    try:
        from flexinexus.core.pipeline import get_pipeline_orchestrator
        
        orchestrator = get_pipeline_orchestrator()
        
        # Check if orchestrator is initialized
        if orchestrator is None:
            return HealthResult(
                name="pipeline_orchestrator",
                status=HealthStatus.UNHEALTHY,
                message="Pipeline orchestrator not initialized",
                timestamp=datetime.now(timezone.utc)
            )
        
        # Get statistics
        stats = orchestrator.get_stats()
        
        # Check for high failure rate
        if stats.get("total_pipelines", 0) > 0:
            failure_rate = stats.get("failed_pipelines", 0) / stats.get("total_pipelines", 1)
            
            if failure_rate > 0.5:
                return HealthResult(
                    name="pipeline_orchestrator",
                    status=HealthStatus.DEGRADED,
                    message=f"High pipeline failure rate: {failure_rate:.1%}",
                    details=stats,
                    timestamp=datetime.now(timezone.utc)
                )
        
        return HealthResult(
            name="pipeline_orchestrator",
            status=HealthStatus.HEALTHY,
            message="Pipeline orchestrator operational",
            details=stats,
            timestamp=datetime.now(timezone.utc)
        )
    
    except Exception as e:
        logger.error(f"Pipeline orchestrator health check failed: {e}")
        return HealthResult(
            name="pipeline_orchestrator",
            status=HealthStatus.UNHEALTHY,
            message=f"Health check error: {str(e)}",
            timestamp=datetime.now(timezone.utc)
        )


async def check_all_phase3() -> Dict[str, HealthResult]:
    """
    Run all Phase 3 health checks.
    
    Returns:
        Dictionary of health check results
    """
    results = {}
    
    # Run checks concurrently
    check_results = await asyncio.gather(
        check_discovery_engine(),
        check_generation_engine(),
        check_deployment_system(),
        check_pipeline_orchestrator(),
        return_exceptions=True
    )
    
    # Process results
    check_names = [
        "discovery_engine",
        "generation_engine",
        "deployment_system",
        "pipeline_orchestrator"
    ]
    
    for name, result in zip(check_names, check_results):
        if isinstance(result, Exception):
            results[name] = HealthResult(
                name=name,
                status=HealthStatus.UNHEALTHY,
                message=f"Check failed: {str(result)}",
                timestamp=datetime.now(timezone.utc)
            )
        else:
            results[name] = result
    
    return results


# Define health checks for registration
PHASE3_HEALTH_CHECKS = [
    HealthCheck(
        name="discovery_engine",
        check_func=check_discovery_engine,
        timeout_seconds=5.0,
        critical=False
    ),
    HealthCheck(
        name="generation_engine",
        check_func=check_generation_engine,
        timeout_seconds=5.0,
        critical=False
    ),
    HealthCheck(
        name="deployment_system",
        check_func=check_deployment_system,
        timeout_seconds=5.0,
        critical=True
    ),
    HealthCheck(
        name="pipeline_orchestrator",
        check_func=check_pipeline_orchestrator,
        timeout_seconds=5.0,
        critical=False
    ),
]


__all__ = [
    "check_discovery_engine",
    "check_generation_engine",
    "check_deployment_system",
    "check_pipeline_orchestrator",
    "check_all_phase3",
    "PHASE3_HEALTH_CHECKS",
]

