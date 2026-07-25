"""CloudPath API application factory.

This is the prepared skeleton, not the implementation. It boots, validates the
curated contract data, applies the cross-cutting concerns that are settled
decisions (origin allowlist, body-size ceiling, contract-data failure
handling), and exposes one extension point for the feature routes.

The deployed topology is two services: this API, and the frontend in a separate
repository deployed to Vercel. The allowed origin is therefore configuration
(`CLOUDPATH_ALLOWED_ORIGINS`), not a constant — see section 15 of
`docs/superpowers/specs/2026-07-24-cloudpath-design.md`.

Routes to build, each declared WITHOUT the `/api` prefix (this module adds it):

    POST /voice/token   short-lived, restricted Gemini Live token
    POST /profile       transcript and answers -> LearnerProfile + RouteState
    POST /lesson        micro-lesson with official AWS SourceRef[]
    POST /adapt         AdaptationDecision, validated against the allowlist
    GET  /health        availability and per-provider state

Register each one in `feature_routers()` as it lands.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from cloudpath_api import __version__
from cloudpath_api.config import Settings, get_settings
from cloudpath_api.session import SESSION_HEADER
from cloudpath_api.store import ContractDataError, load_all

logger = logging.getLogger("cloudpath")


def feature_routers() -> Sequence[APIRouter]:
    """The feature routes, mounted under `/api`.

    Empty by design: the repository is prepared for development, and the
    endpoints are the development work. Append each router here as it is built
    so `main.py` stays the single place that knows the mounted surface.
    """
    return ()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Validate the curated contract data at startup: a malformed fixture must
    # fail here, not halfway through the demo.
    load_all()
    settings = get_settings()
    logger.info(
        "cloudpath api ready",
        extra={
            "environment": settings.environment,
            "demo_mode": settings.demo_mode,
            "claude": settings.claude_configured,
            "gemini": settings.gemini_configured,
            "aws_mcp": settings.aws_mcp_configured,
            "routes": len(feature_routers()),
        },
    )
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title="CloudPath API",
        version=__version__,
        summary="Voice tokens, learner profile, micro-lesson, and route adaptation.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["content-type", SESSION_HEADER],
        max_age=600,
    )

    max_body = settings.max_body_bytes

    @app.middleware("http")
    async def limit_body_size(request: Request, call_next):  # noqa: ANN001, ANN202
        declared = request.headers.get("content-length")
        if declared is not None:
            try:
                if int(declared) > max_body:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": {"code": "body_too_large", "limit": max_body}},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": {"code": "invalid_content_length"}},
                )
        return await call_next(request)

    @app.exception_handler(ContractDataError)
    async def contract_data_error(
        request: Request, exc: ContractDataError
    ) -> JSONResponse:  # noqa: ARG001
        # The reason names the offending file; it never contains user content.
        logger.error("contract data error", extra={"reason": str(exc)})
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": {"code": "contract_data_error"}},
        )

    for router in feature_routers():
        app.include_router(router, prefix="/api")

    return app


app = create_app()
