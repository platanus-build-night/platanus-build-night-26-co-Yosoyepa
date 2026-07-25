"""FastAPI dependencies shared by every route.

Settings and all budget trackers are app-scoped: they live on
`request.app.state`, never in module-level singletons. Two `create_app`
instances (production app, test app, another slice's app) therefore get fully
isolated settings and counters; spending in one app cannot be observed from
another. `install_app_state` attaches them explicitly; the dependencies fall
back to lazy per-app construction so an app that has not been installed still
works, just with env-derived settings.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status

from cloudpath_api.config import Settings, get_settings
from cloudpath_api.session import (
    SESSION_HEADER,
    BudgetExceeded,
    BudgetKind,
    GlobalBudgetExceeded,
    GlobalClaudeProfileBudget,
    GlobalMiniMaxProfileBudget,
    GlobalVoiceBudget,
    SessionBudgetTracker,
)


def install_app_state(app: FastAPI, settings: Settings) -> None:
    """Attach settings and fresh budget trackers to one app instance.

    `create_app` calls this so the settings it was given — not the process-wide
    env singleton — are what the routes resolve, and so each app gets its own
    counters.
    """
    app.state.settings = settings
    app.state.session_budget = SessionBudgetTracker(settings.budget)
    app.state.global_voice_budget = GlobalVoiceBudget(
        settings.budget.max_voice_tokens_global
    )
    app.state.global_claude_profile_budget = GlobalClaudeProfileBudget(
        settings.budget.max_claude_profile_calls_global
    )
    app.state.global_minimax_profile_budget = GlobalMiniMaxProfileBudget(
        settings.budget.max_minimax_profile_calls_global
    )


def reset_budget_tracker(app: FastAPI | None = None) -> None:
    """Test seam kept for the shared conftest.

    With app-scoped state, building a fresh app is the real reset, so the
    no-argument form is a no-op. When an app is passed, its trackers are
    rebuilt from that app's own settings.
    """
    if app is None:
        return
    install_app_state(app, app.state.settings)


async def get_app_settings(request: Request) -> Settings:
    """The settings of *this* app instance.

    Falls back to env-derived settings (attached per app, still not a shared
    route dependency) when `install_app_state` was not called.
    """
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        settings = get_settings()
        request.app.state.settings = settings
    return settings


def get_budget_tracker(
    request: Request, settings: SettingsDep
) -> SessionBudgetTracker:
    tracker = getattr(request.app.state, "session_budget", None)
    if tracker is None:
        tracker = SessionBudgetTracker(settings.budget)
        request.app.state.session_budget = tracker
    return tracker


def get_global_voice_budget(
    request: Request, settings: SettingsDep
) -> GlobalVoiceBudget:
    budget = getattr(request.app.state, "global_voice_budget", None)
    if budget is None:
        budget = GlobalVoiceBudget(settings.budget.max_voice_tokens_global)
        request.app.state.global_voice_budget = budget
    return budget


def get_global_claude_profile_budget(
    request: Request, settings: SettingsDep
) -> GlobalClaudeProfileBudget:
    budget = getattr(request.app.state, "global_claude_profile_budget", None)
    if budget is None:
        budget = GlobalClaudeProfileBudget(
            settings.budget.max_claude_profile_calls_global
        )
        request.app.state.global_claude_profile_budget = budget
    return budget


def get_global_minimax_profile_budget(
    request: Request, settings: SettingsDep
) -> GlobalMiniMaxProfileBudget:
    budget = getattr(request.app.state, "global_minimax_profile_budget", None)
    if budget is None:
        budget = GlobalMiniMaxProfileBudget(
            settings.budget.max_minimax_profile_calls_global
        )
        request.app.state.global_minimax_profile_budget = budget
    return budget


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


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
BudgetDep = Annotated[SessionBudgetTracker, Depends(get_budget_tracker)]
GlobalBudgetDep = Annotated[GlobalVoiceBudget, Depends(get_global_voice_budget)]
GlobalClaudeProfileBudgetDep = Annotated[
    GlobalClaudeProfileBudget,
    Depends(get_global_claude_profile_budget),
]
GlobalMiniMaxProfileBudgetDep = Annotated[
    GlobalMiniMaxProfileBudget,
    Depends(get_global_minimax_profile_budget),
]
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
