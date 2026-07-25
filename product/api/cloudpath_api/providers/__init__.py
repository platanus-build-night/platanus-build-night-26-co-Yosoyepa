"""Provider adapters.

Each adapter isolates one external SDK or transport so tests and the demo can
swap it for a deterministic fixture. Adapters never raise into a route: they
return a `ProviderOutcome` and the route decides which fallback to serve.
"""

from cloudpath_api.providers.base import (
    ProviderOutcome,
    ProviderUnsafeToRetry,
    bounded_call,
    not_configured,
)

__all__ = [
    "ProviderOutcome",
    "ProviderUnsafeToRetry",
    "bounded_call",
    "not_configured",
]
