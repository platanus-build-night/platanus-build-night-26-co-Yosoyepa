"""FastAPI dependencies shared by every route."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from cloudpath_api.config import Settings, get_settings
from cloudpath_api.session import (
    SESSION_HEADER,
    BudgetExceeded,
    BudgetKind,
    GlobalBudgetExceeded,
    GlobalVoiceBudget,
    SessionBudgetTracker,
)

_tracker: SessionBudgetTracker | None = None
_global_voice_budget: GlobalVoiceBudget | None = None


def get_budget_tracker() -> SessionBudgetTracker:
    global _tracker
    if _tracker is None:
        _tracker = SessionBudgetTracker(get_settings().budget)
    return _tracker


def get_global_voice_budget() -> GlobalVoiceBudget:
    global _global_voice_budget
    if _global_voice_budget is None:
        _global_voice_budget = GlobalVoiceBudget(
            get_settings().budget.max_voice_tokens_global
        )
    return _global_voice_budget


def reset_budget_tracker() -> None:
    """Test seam: drop all in-memory counters."""
    global _tracker, _global_voice_budget
    _tracker = None
    _global_voice_budget = None


async def get_session_id(
    session_id: Annotated[str | None, Header(alias=SESSION_HEADER)] = None,
) -> str:
    """Anonymous, browser-supplied session id.

    It is only a budget key. It is never persisted, never joined with personal
    data, and an absent header falls back to a shared anonymous bucket so the
    caps still apply.
    """
    if not session_id:
        return "anonymous"
    return session_id[:64]


SettingsDep = Annotated[Settings, Depends(get_settings)]
BudgetDep = Annotated[SessionBudgetTracker, Depends(get_budget_tracker)]
GlobalBudgetDep = Annotated[GlobalVoiceBudget, Depends(get_global_voice_budget)]
SessionIdDep = Annotated[str, Depends(get_session_id)]


def spend_or_429(
    tracker: SessionBudgetTracker,
    session_id: str,
    kind: BudgetKind,
) -> None:
    """Consume one budget unit, or reject with 429 and a stable error code."""
    try:
        tracker.spend(session_id, kind)
    except BudgetExceeded as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": "session_budget_exhausted",
                "kind": error.kind.value,
                "limit": error.limit,
            },
        ) from error


def spend_global_voice_or_429(budget: GlobalVoiceBudget) -> None:
    """Consume one global voice-token unit, or reject with 429."""
    try:
        budget.spend()
    except GlobalBudgetExceeded as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": "global_voice_budget_exhausted",
                "limit": error.limit,
            },
        ) from error
