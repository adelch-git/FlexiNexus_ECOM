from __future__ import annotations

import logging
from typing import Any, Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings, get_settings
from .telemetry import RequestContextMiddleware, TimingMiddleware, setup_logging
from .services.ontology import warmup_ontology
from .utils.redis_cache import RedisCache

logger = logging.getLogger("app.main")



def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings)

    app = FastAPI(title=settings.app_name, version=settings.app_version)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(TimingMiddleware)

    warmup_ontology(settings.ontology_dir, settings.generated_dir)

    @app.get("/healthz", tags=["system"])
    async def health() -> Dict[str, Any]:
        redis_status: Dict[str, Any] = {"enabled": settings.redis_enabled}
        if settings.redis_enabled:
            try:
                cache = RedisCache(settings.redis_url or "", ssl=settings.redis_ssl)
                redis_status["available"] = cache.available()
            except Exception as exc:  # pragma: no cover - health check only
                redis_status["available"] = False
                redis_status["error"] = str(exc)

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
        status = "ok"
        if settings.redis_enabled and not redis_status.get("available", False):
            status = "degraded"
        if settings.default_platform == "amazon" and not paapi_status["configured"]:
            status = "degraded"
        if settings.default_platform == "ebay" and not ebay_status["configured"]:
            status = "degraded"

        return {
            "status": status,
            "app": {
                "name": settings.app_name,
                "version": settings.app_version,
                "environment": settings.environment,
            },
            "platforms": {
                "default": settings.default_platform,
                "amazon": paapi_status,
                "ebay": ebay_status,
            },
            "paapi": paapi_status,
            "llm": llm_status,
            "redis": redis_status,
        }

    from .routers.suggestions import router as suggestions_router

    app.include_router(suggestions_router, prefix="/api")

    if settings.enable_admin:
        try:
            from .routers.admin import router as admin_router  # type: ignore
            app.include_router(admin_router)
        except ImportError:
            logger.debug("Admin router not available")
        try:
            from .admin.generate_from_amazon import router as generate_router  # type: ignore
            app.include_router(generate_router, prefix="/admin")
        except ImportError:
            logger.debug("Admin generate router not available")

    return app



app = create_app()
