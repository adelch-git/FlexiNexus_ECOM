"""
Prometheus metrics stub for e-commerce pack compatibility.
"""

def update_graphql_cost(platform: str, cost: float, threshold: float):
    """Update GraphQL cost metrics (stub - no-op)."""
    pass


def inc_adapter_backoff(platform: str):
    """Increment adapter backoff counter (stub - no-op)."""
    pass


__all__ = ["update_graphql_cost", "inc_adapter_backoff"]