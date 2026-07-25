"""Shared provider-adapter machinery: bounded calls, one retry, degradation.

Every outbound provider call goes through `bounded_call`. It enforces the hard
limit from `ProviderTimeouts`, allows at most one retry when the failure is
safe to repeat, and never raises into a route: the caller receives an outcome
and decides which deterministic fallback to use. That keeps the judged path
alive when Gemini, Claude, or the AWS Knowledge MCP is slow or down.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Awaitable, Callable, Generic, TypeVar

from cloudpath_api.models import ProviderState

T = TypeVar("T")

logger = logging.getLogger("cloudpath.providers")


class ProviderUnsafeToRetry(Exception):
    """Raised by an adapter when repeating the call would not be safe."""


class ProviderResponseRejected(ValueError):
    """A provider response failed local format or schema validation.

    The exception deliberately carries only a fixed message. Adapters should
    use it as the retry allowlist boundary without attaching provider output,
    learner content, prompts, or validation details.
    """

    def __init__(self) -> None:
        super().__init__("provider response rejected")


@dataclass(slots=True)
class ProviderOutcome(Generic[T]):
    """Result of a bounded provider call.

    `value` is None whenever the call did not produce a validated payload. The
    caller must then fall back deterministically rather than surfacing an
    error to the user.
    """

    value: T | None
    state: ProviderState
    duration_s: float
    attempts: int
    slow: bool = False
    reason: str | None = None

    @property
    def ok(self) -> bool:
        return self.value is not None

    @property
    def degraded(self) -> bool:
        return self.value is None or self.state is not ProviderState.READY


async def bounded_call(
    operation: Callable[[], Awaitable[T]],
    *,
    provider: str,
    warn_s: float,
    hard_s: float,
    retry: bool = True,
    retry_for: tuple[type[Exception], ...] = (),
) -> ProviderOutcome[T]:
    """Run `operation` under a hard deadline with at most one selective retry.

    Logs provider, duration, outcome, and attempt count only. Transcripts,
    prompts, response bodies, and exception messages are never logged. Generic
    exceptions are retried only when their type is explicitly allowlisted in
    ``retry_for``; timeouts and ``ProviderUnsafeToRetry`` are never retried.
    """
    loop = asyncio.get_running_loop()
    started = loop.time()
    attempts = 0
    reason: str | None = None
    max_attempts = 2 if retry else 1

    while attempts < max_attempts:
        attempts += 1
        remaining = hard_s - (loop.time() - started)
        if remaining <= 0:
            reason = "deadline_exhausted"
            break
        try:
            value = await asyncio.wait_for(operation(), timeout=remaining)
        except asyncio.TimeoutError:
            reason = "timeout"
            # A timeout consumed the shared deadline; retrying cannot help.
            break
        except ProviderUnsafeToRetry as error:
            reason = f"unsafe_to_retry:{type(error).__name__}"
            break
        except Exception as error:  # noqa: BLE001 - adapters must not leak
            reason = f"error:{type(error).__name__}"
            if (
                attempts >= max_attempts
                or not retry
                or not isinstance(error, retry_for)
            ):
                break
            continue
        else:
            duration = loop.time() - started
            outcome = ProviderOutcome(
                value=value,
                state=ProviderState.READY,
                duration_s=duration,
                attempts=attempts,
                slow=duration >= warn_s,
            )
            logger.info(
                (
                    "provider call ok provider=%s reason=ok "
                    "duration_s=%.3f attempts=%d"
                ),
                provider,
                duration,
                attempts,
                extra={
                    "provider": provider,
                    "duration_s": round(duration, 3),
                    "attempts": attempts,
                    "slow": outcome.slow,
                },
            )
            return outcome

    duration = loop.time() - started
    state = (
        ProviderState.DEGRADED
        if reason in {"timeout", "deadline_exhausted"}
        else ProviderState.UNAVAILABLE
    )
    logger.warning(
        (
            "provider call failed provider=%s reason=%s "
            "duration_s=%.3f attempts=%d"
        ),
        provider,
        reason,
        duration,
        attempts,
        extra={
            "provider": provider,
            "duration_s": round(duration, 3),
            "attempts": attempts,
            "reason": reason,
        },
    )
    return ProviderOutcome(
        value=None,
        state=state,
        duration_s=duration,
        attempts=attempts,
        slow=duration >= warn_s,
        reason=reason,
    )


def not_configured(provider: str) -> ProviderOutcome[None]:
    """Outcome for a provider with no credentials or in deterministic mode."""
    logger.info("provider skipped", extra={"provider": provider})
    return ProviderOutcome(
        value=None,
        state=ProviderState.NOT_CONFIGURED,
        duration_s=0.0,
        attempts=0,
        reason="not_configured",
    )
