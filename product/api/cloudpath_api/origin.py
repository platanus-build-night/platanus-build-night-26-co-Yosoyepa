"""Strict `Origin` validation for the voice-token endpoint.

CORS only governs whether a *browser* may read a cross-origin response; it does
not stop a non-browser client from calling the endpoint, and it does not bind a
minted token to an origin (see section 15 of the design spec). The token route
therefore re-checks the `Origin` header against the same allowlist
(`CLOUDPATH_ALLOWED_ORIGINS`) and rejects an absent or unknown origin with 403
before any budget is spent or any provider call is made.
"""

from __future__ import annotations

from fastapi import HTTPException, Request, status

from cloudpath_api.deps import SettingsDep


async def require_allowed_origin(
    request: Request,
    settings: SettingsDep,
) -> None:
    """Pass when the request carries an allowlisted `Origin`; else 403."""
    origin = request.headers.get("origin")
    if origin is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "origin_required"},
        )
    if origin not in settings.allowed_origins:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "origin_not_allowed"},
        )
