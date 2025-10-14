"""
Optimization Package - Performance optimization components.

Provides:
- Caching (from utils.cache, utils.redis_cache)
- Parallel Processing (parallel)
- Connection Pooling (pooling)

Phase 3 Sprint 4 - Performance optimization.
"""

# Import existing caching
from flexinexus.core.utils.cache import TTLCache
from flexinexus.core.utils.redis_cache import RedisCache

# Import parallel processing
from .parallel import (
    ParallelProcessor,
    Task,
    TaskResult,
    TaskPriority,
    get_parallel_processor,
)

# Import connection pooling
from .pooling import (
    HTTPClientPool,
    get_http_client_pool,
)

__all__ = [
    # Caching
    "TTLCache",
    "RedisCache",
    # Parallel Processing
    "ParallelProcessor",
    "Task",
    "TaskResult",
    "TaskPriority",
    "get_parallel_processor",
    # Connection Pooling
    "HTTPClientPool",
    "get_http_client_pool",
]

