"""
eBay Inventory Mapping - Rate Limiting.

Production-ready rate limiting for eBay Inventory Mapping endpoints:
- /recommend: 30 requests/minute
- /preview: 60 requests/minute
- /publish: 10 requests/minute

Architecture: Token bucket algorithm with Redis backend
Quality: Production-ready, distributed rate limiting, comprehensive metrics
"""

from __future__ import annotations

import logging
from typing import Optional
from functools import wraps

from fastapi import Request, HTTPException, status

from flexinexus.core.reliability import get_rate_limiter, RateLimitExceeded

logger = logging.getLogger("app.wrappers.ebay_inventory.rate_limiting")


# ============================================================================
# RATE LIMIT CONFIGURATION
# ============================================================================

# Rate limits per endpoint (requests per minute)
RATE_LIMITS = {
    "recommend": 30,  # AI-powered recommendations (expensive)
    "preview": 60,    # Preview mapping (moderate)
    "publish": 10,    # Publish mapping (critical, low volume)
    "health": 120,    # Health check (lightweight)
}

# Convert to requests per second for token bucket
RATE_LIMITS_PER_SECOND = {
    key: value / 60.0 for key, value in RATE_LIMITS.items()
}


# ============================================================================
# RATE LIMIT DECORATOR
# ============================================================================

def rate_limit_ebay_endpoint(endpoint_name: str):
    """
    Rate limit decorator for eBay Inventory Mapping endpoints.
    
    Uses FlexiNexus Core RateLimiter with token bucket algorithm.
    
    Args:
        endpoint_name: Endpoint name (recommend, preview, publish, health)
    
    Usage:
        @router.post("/recommend")
        @rate_limit_ebay_endpoint("recommend")
        async def recommend_endpoint():
            ...
    
    Raises:
        HTTPException: 429 Too Many Requests if rate limit exceeded
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract request from args/kwargs
            request: Optional[Request] = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            if request is None:
                for value in kwargs.values():
                    if isinstance(value, Request):
                        request = value
                        break
            
            if request is None:
                logger.warning(f"No Request object found for rate limiting: {endpoint_name}")
                # Proceed without rate limiting if no request found
                return await func(*args, **kwargs)
            
            # Get client identifier (IP address or session ID)
            client_id = _get_client_identifier(request)
            
            # Get rate limiter
            limiter = get_rate_limiter()
            
            # Get rate limit for this endpoint
            limit_per_minute = RATE_LIMITS.get(endpoint_name, 60)
            window_seconds = 60.0
            
            try:
                # Check rate limit
                await limiter.check_or_raise(
                    identifier=client_id,
                    limit_key=f"ebay_inventory:{endpoint_name}",
                    limit=limit_per_minute,
                    window=window_seconds,
                    tokens=1.0,
                )
            except RateLimitExceeded as exc:
                # Log rate limit exceeded
                logger.warning(
                    f"Rate limit exceeded for {endpoint_name}: "
                    f"client={client_id}, limit={exc.limit}/{exc.window}s"
                )
                
                # Return 429 Too Many Requests
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "message": f"Rate limit exceeded for {endpoint_name}",
                        "limit": exc.limit,
                        "window_seconds": exc.window,
                        "retry_after_seconds": round(exc.retry_after, 2),
                        "endpoint": endpoint_name,
                    },
                )
            
            # Rate limit passed - execute endpoint
            return await func(*args, **kwargs)
        
        return wrapper
    
    return decorator


def _get_client_identifier(request: Request) -> str:
    """
    Get client identifier for rate limiting.
    
    Priority:
    1. User ID (if authenticated)
    2. Session ID (if available)
    3. IP address
    
    Args:
        request: FastAPI request
    
    Returns:
        Client identifier string
    """
    # Try to get user ID from request state (if authenticated)
    if hasattr(request.state, "user_id"):
        return f"user:{request.state.user_id}"
    
    # Try to get session ID from cookies
    session_id = request.cookies.get("session_id")
    if session_id:
        return f"session:{session_id}"
    
    # Fall back to IP address
    # Check for X-Forwarded-For header (proxy/load balancer)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Take first IP in chain
        ip = forwarded_for.split(",")[0].strip()
        return f"ip:{ip}"
    
    # Use direct client IP
    if request.client:
        return f"ip:{request.client.host}"
    
    # Fallback to unknown
    return "ip:unknown"


# ============================================================================
# RATE LIMIT STATISTICS
# ============================================================================

class RateLimitStats:
    """
    Track rate limit statistics for monitoring.
    
    Features:
    - Per-endpoint counters
    - Total requests
    - Rate limit violations
    - Success rate
    """
    
    def __init__(self):
        """Initialize statistics."""
        self.stats = {
            "total_requests": 0,
            "total_allowed": 0,
            "total_denied": 0,
            "by_endpoint": {},
        }
    
    def record_request(self, endpoint: str, allowed: bool):
        """
        Record rate limit check.
        
        Args:
            endpoint: Endpoint name
            allowed: Whether request was allowed
        """
        self.stats["total_requests"] += 1
        
        if allowed:
            self.stats["total_allowed"] += 1
        else:
            self.stats["total_denied"] += 1
        
        # Per-endpoint stats
        if endpoint not in self.stats["by_endpoint"]:
            self.stats["by_endpoint"][endpoint] = {
                "requests": 0,
                "allowed": 0,
                "denied": 0,
            }
        
        self.stats["by_endpoint"][endpoint]["requests"] += 1
        if allowed:
            self.stats["by_endpoint"][endpoint]["allowed"] += 1
        else:
            self.stats["by_endpoint"][endpoint]["denied"] += 1
    
    def get_stats(self) -> dict:
        """Get statistics."""
        total = self.stats["total_requests"]
        success_rate = (
            self.stats["total_allowed"] / total
            if total > 0 else 1.0
        )
        
        return {
            **self.stats,
            "success_rate": round(success_rate, 3),
        }
    
    def reset(self):
        """Reset statistics."""
        self.stats = {
            "total_requests": 0,
            "total_allowed": 0,
            "total_denied": 0,
            "by_endpoint": {},
        }


# Singleton instance
_rate_limit_stats = RateLimitStats()


def get_rate_limit_stats() -> RateLimitStats:
    """Get rate limit statistics instance."""
    return _rate_limit_stats


# ============================================================================
# HEALTH CHECK
# ============================================================================

async def check_rate_limiter_health() -> bool:
    """
    Check if rate limiter is healthy.
    
    Returns:
        True if healthy, False otherwise
    """
    try:
        limiter = get_rate_limiter()
        
        # Test rate limiter with dummy check
        allowed = await limiter.check(
            identifier="health_check",
            limit_key="health_check",
            limit=1000,
            window=60.0,
            tokens=0.0,  # Don't consume tokens
        )
        
        return True
    except Exception as e:
        logger.error(f"Rate limiter health check failed: {e}")
        return False


__all__ = [
    "rate_limit_ebay_endpoint",
    "RATE_LIMITS",
    "RateLimitStats",
    "get_rate_limit_stats",
    "check_rate_limiter_health",
]

