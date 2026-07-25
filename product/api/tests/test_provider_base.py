"""Unit tests for safe provider logging and selective retry behavior."""

from __future__ import annotations

import asyncio
import logging

from cloudpath_api.models import ProviderState
from cloudpath_api.providers.base import (
    ProviderResponseRejected,
    ProviderUnsafeToRetry,
    bounded_call,
)


def test_provider_response_rejected_has_fixed_safe_message() -> None:
    error = ProviderResponseRejected()

    assert str(error) == "provider response rejected"


async def test_failure_log_renders_safe_metadata_without_exception_text(
    caplog,
) -> None:
    secret = "sk-live-do-not-log-this"

    async def operation() -> str:
        raise ValueError(secret)

    with caplog.at_level(logging.WARNING, logger="cloudpath.providers"):
        outcome = await bounded_call(
            operation,
            provider="claude",
            warn_s=1.0,
            hard_s=1.0,
            retry=False,
        )

    assert outcome.reason == "error:ValueError"
    assert outcome.attempts == 1
    assert "provider call failed" in caplog.text
    assert "provider=claude" in caplog.text
    assert "reason=error:ValueError" in caplog.text
    assert "duration_s=" in caplog.text
    assert "attempts=1" in caplog.text
    assert secret not in caplog.text


async def test_allowlisted_value_error_is_retried_once() -> None:
    calls = 0

    async def operation() -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise ValueError("temporary malformed output")
        return "validated"

    outcome = await bounded_call(
        operation,
        provider="claude",
        warn_s=1.0,
        hard_s=1.0,
        retry=True,
        retry_for=(ValueError,),
    )

    assert outcome.value == "validated"
    assert outcome.attempts == 2
    assert calls == 2


async def test_non_allowlisted_error_is_not_retried() -> None:
    calls = 0

    async def operation() -> str:
        nonlocal calls
        calls += 1
        raise RuntimeError("not retryable")

    outcome = await bounded_call(
        operation,
        provider="claude",
        warn_s=1.0,
        hard_s=1.0,
        retry=True,
        retry_for=(ValueError,),
    )

    assert outcome.reason == "error:RuntimeError"
    assert outcome.attempts == 1
    assert calls == 1


async def test_timeout_is_not_retried_even_when_allowlisted() -> None:
    calls = 0

    async def operation() -> str:
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.05)
        return "too late"

    outcome = await bounded_call(
        operation,
        provider="claude",
        warn_s=0.001,
        hard_s=0.01,
        retry=True,
        retry_for=(Exception,),
    )

    assert outcome.reason == "timeout"
    assert outcome.attempts == 1
    assert calls == 1


async def test_unsafe_error_is_not_retried_even_when_allowlisted(caplog) -> None:
    calls = 0
    secret = "private-provider-response"

    async def operation() -> str:
        nonlocal calls
        calls += 1
        raise ProviderUnsafeToRetry(secret)

    with caplog.at_level(logging.WARNING, logger="cloudpath.providers"):
        outcome = await bounded_call(
            operation,
            provider="claude",
            warn_s=1.0,
            hard_s=1.0,
            retry=True,
            retry_for=(Exception,),
        )

    assert outcome.reason == "unsafe_to_retry:ProviderUnsafeToRetry"
    assert outcome.attempts == 1
    assert calls == 1
    assert secret not in caplog.text


async def test_exhausted_deadline_is_degraded_without_calling_operation() -> None:
    calls = 0

    async def operation() -> str:
        nonlocal calls
        calls += 1
        return "unexpected"

    outcome = await bounded_call(
        operation,
        provider="claude",
        warn_s=1.0,
        hard_s=0.0,
        retry=True,
        retry_for=(ProviderResponseRejected,),
    )

    assert outcome.reason == "deadline_exhausted"
    assert outcome.state is ProviderState.DEGRADED
    assert calls == 0
