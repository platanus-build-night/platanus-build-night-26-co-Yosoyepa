"""Shared test fixtures.

Tests run in deterministic mode by default: no credentials, no outbound calls.
That is the same mode the rehearsed demo falls back to, so the suite exercises
the path that must never break.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cloudpath_api.config import Settings
from cloudpath_api.config import get_settings as real_get_settings
from cloudpath_api.deps import reset_budget_tracker
from cloudpath_api.main import create_app


@pytest.fixture
def demo_settings() -> Settings:
    """Deterministic settings: demo mode on, no provider credentials."""
    return Settings(
        environment="local",
        demo_mode=True,
        anthropic_api_key=None,
        minimax_api_key=None,
        gemini_api_key=None,
        allowed_origins=["http://localhost:5173"],
    )


@pytest.fixture
def live_settings() -> Settings:
    """Settings that look configured, for adapter-level tests with fakes."""
    return Settings(
        environment="local",
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key=None,
        gemini_api_key="test-only-not-a-real-key",
        allowed_origins=["http://localhost:5173"],
    )


@pytest.fixture
def client(demo_settings: Settings) -> Iterator[TestClient]:
    reset_budget_tracker()
    app = create_app(demo_settings)
    app.dependency_overrides[real_get_settings] = lambda: demo_settings
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    reset_budget_tracker()
