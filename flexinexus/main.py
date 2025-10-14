"""
FlexiNexus Core - Main Application Entry Point

Universal AI-Native API Integration Platform
Architecture: Core → Packs → Wrappers
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from fastapi import FastAPI
from starlette.responses import Response
from fastapi.middleware.cors import CORSMiddleware

from flexinexus.core.config import Settings, get_settings
from flexinexus.core.telemetry import RequestContextMiddleware, TimingMiddleware, setup_logging

logger = logging.getLogger("flexinexus.main")


def create_app() -> FastAPI:
    """Create FlexiNexus Core application with full observability and security."""
    settings = get_settings()
    setup_logging(settings)

    # Initialize OpenTelemetry observability
    try:
        from flexinexus.core.observability import setup_telemetry
        setup_telemetry(
            service_name=settings.app_name,
            service_version=settings.app_version,
            environment=settings.environment,
            jaeger_endpoint=getattr(settings, 'jaeger_endpoint', None),
            otlp_endpoint=getattr(settings, 'otlp_endpoint', None),
            prometheus_enabled=True
        )
        logger.info("✅ OpenTelemetry observability initialized")
    except Exception as e:
        logger.warning(f"Observability setup failed (non-critical): {e}")

    # Initialize SLA thresholds metrics
    try:
        from flexinexus.core.metrics.prometheus import update_sla_thresholds
        update_sla_thresholds(settings.sla_hot_p95_ms, settings.sla_cold_p95_ms)
    except Exception as e:
        logger.warning(f"SLA metrics initialization failed: {e}")

    app = FastAPI(
        title="FlexiNexus Core",
        version=settings.app_version,
        description="Universal AI-Native API Integration Platform"
    )

    # Security: Register exception handlers
    try:
        from flexinexus.core.security import (
            RateLimitMiddleware,
            SecurityEventMiddleware,
            register_security_handlers,
            get_rate_limiter,
        )
        register_security_handlers(app)
        get_rate_limiter(settings)  # Initialize with settings
        security_middleware_available = True
        logger.info("✅ Security middleware initialized")
    except Exception as e:
        logger.warning(f"Security middleware unavailable (non-critical): {e}")
        security_middleware_available = False

    # Middleware (order matters: last added = first executed)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=settings.cors_credentials,
        allow_methods=settings.cors_methods.split(","),
        allow_headers=settings.cors_headers.split(",") if settings.cors_headers != "*" else ["*"],
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(TimingMiddleware)

    # Security middleware (if available)
    if security_middleware_available:
        app.add_middleware(SecurityEventMiddleware)
        app.add_middleware(RateLimitMiddleware)

    # eBay Token Injection Middleware (for wrapper)
    try:
        from wrappers.ebay_inventory.middleware import EbayTokenMiddleware
        app.add_middleware(EbayTokenMiddleware)
        logger.info("✅ eBay Token Injection Middleware loaded")
    except Exception as e:
        logger.debug(f"eBay Token Middleware not available: {e}")

    # Warmup ontology
    try:
        from flexinexus.core.services.ontology import warmup_ontology
        warmup_ontology(settings.ontology_dir, settings.generated_dir)
        logger.info("✅ Ontology warmup completed")
    except Exception as e:
        logger.warning(f"Ontology warmup failed (non-critical): {e}")

    # Background Tasks: Scheduler service
    try:
        from flexinexus.core.services.scheduler_service import start_scheduler
        scheduler_started = start_scheduler(settings)
        if scheduler_started:
            logger.info("✅ Background scheduler started")
        else:
            logger.info("Background scheduler not started (admin disabled)")
    except Exception as e:
        logger.warning(f"Background scheduler unavailable: {e}")

    # ═══════════════════════════════════════════════════════════════════
    # HEALTH CHECK ENDPOINTS
    # ═══════════════════════════════════════════════════════════════════

    @app.get("/healthz", tags=["system"])
    async def health() -> Dict[str, Any]:
        """Main health check endpoint."""
        try:
            from flexinexus.core.metrics.prometheus import update_service_up
        except ImportError:
            update_service_up = None

        redis_status: Dict[str, Any] = {"enabled": settings.redis_enabled}
        if settings.redis_enabled:
            try:
                from flexinexus.core.utils.redis_cache import RedisCache
                cache = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
                ok = cache.available()
                redis_status["available"] = ok
                if update_service_up:
                    try:
                        update_service_up("redis", ok)
                    except Exception:
                        pass
            except Exception as exc:
                redis_status["available"] = False
                redis_status["error"] = str(exc)
                logger.debug("Redis health check error: %s", exc)

        paapi_status = {
            "configured": settings.paapi_enabled,
            "host": settings.paapi_host,
            "region": settings.paapi_region,
            "default": settings.default_platform == "amazon",
        }
        ebay_status = {
            "configured": settings.ebay_enabled,
            "env": settings.ebay_env,
            "default": settings.default_platform == "ebay",
        }
        llm_status = {
            "configured": settings.llm_enabled,
            "provider": settings.llm_provider,
        }

        tok = getattr(settings, 'shopify_access_token', None)
        admin_mode = bool(tok and not str(tok).strip().startswith('<<<'))
        shopify_status = {
            "configured": bool(settings.shopify_shop_domain) or admin_mode,
            "shop": settings.shopify_shop_domain,
            "default": settings.default_platform == "shopify",
            "mode": "admin" if admin_mode else ("public" if settings.shopify_shop_domain else None),
        }

        # Update service_up gauges
        if update_service_up:
            try:
                update_service_up("ebay", bool(ebay_status["configured"]))
                update_service_up("shopify", bool(shopify_status["configured"]))
                update_service_up("amazon", bool(paapi_status["configured"]))
                update_service_up("llm", bool(llm_status["configured"]))
            except Exception:
                pass

        status = "ok"
        if settings.redis_enabled and not redis_status.get("available", False):
            status = "degraded"
        if settings.default_platform == "amazon" and not paapi_status["configured"]:
            status = "degraded"
        if settings.default_platform == "ebay" and not ebay_status["configured"]:
            status = "degraded"

        # Check wrappers availability
        wrappers_status = {}
        try:
            from wrappers.ebay_inventory import __version__ as ebay_inventory_version
            wrappers_status["ebay_inventory"] = {
                "available": True,
                "version": ebay_inventory_version,
                "endpoint": "/wrappers/ebay-inventory/health",
            }
        except ImportError:
            wrappers_status["ebay_inventory"] = {
                "available": False,
                "version": None,
                "endpoint": None,
            }

        return {
            "status": status,
            "app": {
                "name": "FlexiNexus Core",
                "version": settings.app_version,
                "environment": settings.environment,
            },
            "platforms": {
                "default": settings.default_platform,
                "amazon": paapi_status,
                "ebay": ebay_status,
                "shopify": shopify_status,
            },
            "wrappers": wrappers_status,
            "redis": redis_status,
            "llm": llm_status,
        }

    @app.get("/healthz/security", tags=["system"])
    async def security_health() -> Dict[str, Any]:
        """Security subsystem health check."""
        if not security_middleware_available:
            return {
                "status": "unavailable",
                "note": "Security middleware not loaded"
            }

        from flexinexus.core.security import get_rate_limiter
        limiter = get_rate_limiter()
        limiter_stats = limiter.get_statistics()

        return {
            "status": "ok",
            "rate_limiter": {
                "enabled": True,
                "configured_endpoints": limiter_stats["configured_endpoints"],
                "active_buckets": limiter_stats["active_buckets"],
                "endpoints": limiter_stats["endpoints"],
            },
            "middleware": {
                "rate_limit": "active",
                "security_events": "active",
            },
            "configuration": {
                "ontology_generate": f"{settings.rate_limit_ontology_generate} req/{settings.rate_limit_ontology_window}s",
                "adapter_create": f"{settings.rate_limit_adapter_create} req/{settings.rate_limit_adapter_window}s",
                "hot_reload": f"{settings.rate_limit_hot_reload} req/{settings.rate_limit_hot_reload_window}s",
                "universal_search": f"{settings.rate_limit_universal_search} req/{settings.rate_limit_universal_window}s",
                "admin_operations": f"{settings.rate_limit_admin_operations} req/{settings.rate_limit_admin_window}s",
            },
            "validation": {
                "input_validation": "active",
                "path_traversal_protection": "active",
                "sql_injection_protection": "active",
                "xss_protection": "active",
            }
        }

    # ═══════════════════════════════════════════════════════════════════
    # METRICS ENDPOINT
    # ═══════════════════════════════════════════════════════════════════

    try:
        from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

        @app.get("/metrics", tags=["system"])
        async def metrics() -> Response:
            """Prometheus metrics endpoint."""
            payload = generate_latest()
            return Response(content=payload, media_type=CONTENT_TYPE_LATEST)

        logger.info("✅ Prometheus metrics endpoint enabled")
    except Exception:
        logger.debug("Prometheus metrics unavailable")

    # ═══════════════════════════════════════════════════════════════════
    # INCLUDE ROUTERS - FlexiNexus Core
    # ═══════════════════════════════════════════════════════════════════

    # Core FlexiNexus Routers (no legacy imports, no fallbacks)
    from flexinexus.routers.suggestions import router as suggestions_router
    from flexinexus.routers.cognitive_mesh import router as cognitive_mesh_router
    from flexinexus.routers.universal import router as universal_router
    from flexinexus.routers.zero_config import router as zero_config_router
    from flexinexus.routers.platforms import router as platforms_router
    from flexinexus.routers.tracking import router as tracking_router
    from flexinexus.routers.ops import router as ops_router

    # Include core routers
    app.include_router(suggestions_router)  # Suggestions API
    app.include_router(cognitive_mesh_router)  # Cognitive Mesh API v2
    app.include_router(universal_router)  # Universal API v2
    app.include_router(zero_config_router)  # Zero-Config Integration v2
    app.include_router(platforms_router, prefix="/api")
    app.include_router(tracking_router, prefix="/api")
    app.include_router(ops_router)

    logger.info("✅ Core routers loaded (7 routers)")

    # ═══════════════════════════════════════════════════════════════════
    # WRAPPERS - Production Applications
    # ═══════════════════════════════════════════════════════════════════

    # eBay Inventory Mapping Wrapper (First Production Wrapper)
    try:
        from wrappers.ebay_inventory import router as ebay_inventory_router
        app.include_router(ebay_inventory_router)
        logger.info("✅ eBay Inventory Mapping Wrapper loaded")
    except ImportError as e:
        logger.warning(f"eBay Inventory Mapping Wrapper not available: {e}")

    # eBay Inventory API Router (Simplified for Frontend)
    try:
        from wrappers.ebay_inventory import api_router, health_router
        app.include_router(api_router)
        app.include_router(health_router)
        logger.info("✅ eBay Inventory Frontend API loaded")
    except ImportError as e:
        logger.warning(f"eBay Inventory Frontend API not available: {e}")

    # eBay OAuth Authentication
    try:
        from wrappers.ebay_inventory.oauth_router import router as ebay_oauth_router
        app.include_router(ebay_oauth_router)
        logger.info("✅ eBay OAuth router loaded")
    except ImportError as e:
        logger.warning(f"eBay OAuth router not available: {e}")

    # eBay Inventory Mapping API (PRODUCTION - AI-powered mapping)
    try:
        from flexinexus.wrappers.ebay_inventory import inventory_mapping_router
        app.include_router(inventory_mapping_router)
        logger.info("✅ eBay Inventory Mapping API loaded (/connectors/ebay)")
    except ImportError as e:
        logger.warning(f"eBay Inventory Mapping API not available: {e}")

    # Gift Genie Wrapper (Demo/Development)
    # Note: Gift Genie is currently in development, not production
    # Uncomment when ready for production
    # try:
    #     from wrappers.gift_genie import router as gift_genie_router
    #     app.include_router(gift_genie_router)
    #     logger.info("✅ Gift Genie Wrapper loaded")
    # except ImportError as e:
    #     logger.warning(f"Gift Genie Wrapper not available: {e}")

    # Admin router (if enabled)
    if settings.enable_admin:
        try:
            from flexinexus.routers.admin import router as admin_router
            app.include_router(admin_router)
            logger.info("✅ Admin router enabled")
        except ImportError:
            logger.debug("Admin router not available")

    logger.info("🚀 FlexiNexus Core application initialized successfully")
    logger.info("   Architecture: Core → Packs → Wrappers")
    logger.info("   Environment: %s", settings.environment)
    logger.info("   Version: %s", settings.app_version)

    return app


# ═══════════════════════════════════════════════════════════════════
# APP INSTANCE (for uvicorn compatibility)
# ═══════════════════════════════════════════════════════════════════

# Lazy app creation - only create when needed
_app_instance = None

def get_app() -> FastAPI:
    """Get or create the FastAPI app instance (lazy creation)."""
    global _app_instance
    if _app_instance is None:
        _app_instance = create_app()
    return _app_instance


class LazyApp:
    """Lazy app proxy that creates the app only when accessed."""
    def __getattr__(self, name):
        return getattr(get_app(), name)

    async def __call__(self, scope, receive, send):
        """Properly forward ASGI calls."""
        app = get_app()
        await app(scope, receive, send)


# For uvicorn: uvicorn flexinexus.main:app
app = LazyApp()  # type: ignore


__all__ = ["app", "create_app", "get_app"]
