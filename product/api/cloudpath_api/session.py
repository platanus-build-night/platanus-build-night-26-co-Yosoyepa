"""Per-session provider budget.

The spec caps one session at six interview questions, separately-budgeted
profile, lesson, and adaptation provider attempts, and two AWS Knowledge MCP
queries. The
backend is stateless and has no database, so the counters live in memory keyed
by an anonymous session id supplied by the browser. That is enough to protect
the USD 10 budget for a demo-scale deployment; it deliberately does not survive
a restart.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import StrEnum
from threading import Lock

from cloudpath_api.config import SessionBudget

SESSION_HEADER = "x-cloudpath-session"


class BudgetKind(StrEnum):
    INTERVIEW_QUESTION = "interview_question"
    VOICE_SESSION = "voice_session"
    CLAUDE_PROFILE = "claude_profile"
    MINIMAX_PROFILE = "minimax_profile"
    CLAUDE_LESSON = "claude_lesson"
    MINIMAX_LESSON = "minimax_lesson"
    CLAUDE_ADAPT = "claude_adapt"
    MINIMAX_ADAPT = "minimax_adapt"
    MCP_QUERY = "mcp_query"


@dataclass(slots=True)
class _Counters:
    created_at: float
    used: dict[str, int] = field(default_factory=dict)


class BudgetExceeded(Exception):
    """The session already spent its allowance for this kind of call."""

    def __init__(self, kind: BudgetKind, limit: int) -> None:
        super().__init__(f"session budget exhausted for {kind.value} (limit {limit})")
        self.kind = kind
        self.limit = limit


class SessionBudgetTracker:
    """Thread-safe in-memory counters with TTL eviction."""

    def __init__(self, budget: SessionBudget) -> None:
        self._budget = budget
        self._lock = Lock()
        self._sessions: dict[str, _Counters] = {}

    def _limit(self, kind: BudgetKind) -> int:
        return {
            BudgetKind.INTERVIEW_QUESTION: self._budget.max_interview_questions,
            BudgetKind.VOICE_SESSION: self._budget.max_voice_sessions,
            BudgetKind.CLAUDE_PROFILE: self._budget.max_claude_profile_calls,
            BudgetKind.MINIMAX_PROFILE: self._budget.max_minimax_profile_calls,
            BudgetKind.CLAUDE_LESSON: self._budget.max_claude_lesson_calls,
            BudgetKind.MINIMAX_LESSON: self._budget.max_minimax_lesson_calls,
            BudgetKind.CLAUDE_ADAPT: self._budget.max_claude_adapt_calls,
            BudgetKind.MINIMAX_ADAPT: self._budget.max_minimax_adapt_calls,
            BudgetKind.MCP_QUERY: self._budget.max_mcp_queries,
        }[kind]

    def _evict_expired(self, now: float) -> None:
        ttl = self._budget.ttl_seconds
        expired = [
            key
            for key, counters in self._sessions.items()
            if now - counters.created_at > ttl
        ]
        for key in expired:
            del self._sessions[key]

    def remaining(self, session_id: str, kind: BudgetKind) -> int:
        with self._lock:
            counters = self._sessions.get(session_id)
            used = counters.used.get(kind.value, 0) if counters else 0
            return max(0, self._limit(kind) - used)

    def spend(self, session_id: str, kind: BudgetKind, amount: int = 1) -> int:
        """Consume `amount` units or raise `BudgetExceeded`.

        Returns the remaining allowance after a successful spend.
        """
        limit = self._limit(kind)
        now = time.monotonic()
        with self._lock:
            self._evict_expired(now)
            counters = self._sessions.setdefault(session_id, _Counters(created_at=now))
            used = counters.used.get(kind.value, 0)
            if used + amount > limit:
                raise BudgetExceeded(kind, limit)
            counters.used[kind.value] = used + amount
            return limit - counters.used[kind.value]

    def reset(self, session_id: str | None = None) -> None:
        with self._lock:
            if session_id is None:
                self._sessions.clear()
            else:
                self._sessions.pop(session_id, None)


class GlobalBudgetExceeded(Exception):
    """The process-wide voice token cap is spent."""

    def __init__(self, limit: int) -> None:
        super().__init__(f"global voice token budget exhausted (limit {limit})")
        self.limit = limit


class GlobalVoiceBudget:
    """Process-wide cap on minted voice tokens.

    The per-session tracker is keyed by `x-cloudpath-session`, a value the
    browser chooses, so a client rotating ids would sidestep it. This counter
    is keyed by nothing the client controls. In-memory like the session
    tracker: a restart resets it, which is acceptable at demo scale.
    """

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._lock = Lock()
        self._used = 0

    @property
    def limit(self) -> int:
        return self._limit

    def remaining(self) -> int:
        with self._lock:
            return max(0, self._limit - self._used)

    def spend(self, amount: int = 1) -> int:
        """Consume `amount` units or raise `GlobalBudgetExceeded`."""
        with self._lock:
            if self._used + amount > self._limit:
                raise GlobalBudgetExceeded(self._limit)
            self._used += amount
            return self._limit - self._used

    def reset(self) -> None:
        with self._lock:
            self._used = 0


class GlobalClaudeProfileBudgetExceeded(Exception):
    """The process-wide Claude profile-route cap is spent."""

    def __init__(self, limit: int) -> None:
        super().__init__(f"global Claude profile budget exhausted (limit {limit})")
        self.limit = limit


class GlobalClaudeProfileBudget:
    """Atomic process-wide cap that session-id rotation cannot bypass."""

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._lock = Lock()
        self._used = 0

    @property
    def limit(self) -> int:
        return self._limit

    def remaining(self) -> int:
        with self._lock:
            return max(0, self._limit - self._used)

    def spend(self, amount: int = 1) -> int:
        with self._lock:
            if self._used + amount > self._limit:
                raise GlobalClaudeProfileBudgetExceeded(self._limit)
            self._used += amount
            return self._limit - self._used

    def reset(self) -> None:
        with self._lock:
            self._used = 0


class GlobalMiniMaxProfileBudgetExceeded(Exception):
    """The process-wide MiniMax profile-route cap is spent."""

    def __init__(self, limit: int) -> None:
        super().__init__(f"global MiniMax profile budget exhausted (limit {limit})")
        self.limit = limit


class GlobalMiniMaxProfileBudget:
    """Atomic process-wide MiniMax cap that session-id rotation cannot bypass."""

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._lock = Lock()
        self._used = 0

    @property
    def limit(self) -> int:
        return self._limit

    def remaining(self) -> int:
        with self._lock:
            return max(0, self._limit - self._used)

    def spend(self, amount: int = 1) -> int:
        with self._lock:
            if self._used + amount > self._limit:
                raise GlobalMiniMaxProfileBudgetExceeded(self._limit)
            self._used += amount
            return self._limit - self._used

    def reset(self) -> None:
        with self._lock:
            self._used = 0
