"""Settings for the CloudPath API boundary.

Secrets live only in backend environment variables. Nothing in this module is
logged or returned by `/api/health`; the health route reports provider *state*
derived from whether a key is present, never the key itself.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = API_DIR.parents[1]

# product/api/cloudpath_api/config.py -> product/contracts
CONTRACTS_DIR = API_DIR.parent / "contracts"
SCHEMAS_DIR = CONTRACTS_DIR / "schemas"
FIXTURES_DIR = CONTRACTS_DIR / "fixtures"
CATALOG_DIR = CONTRACTS_DIR / "catalog"


# The nested groups below are plain models, not `BaseSettings`. A nested
# `BaseSettings` reads its own fields from the environment *without* the outer
# prefix, so `CLAUDE_HARD_S` or `TTL_SECONDS` would silently override a timeout
# and break the "every CloudPath variable is CLOUDPATH_-prefixed" contract.
# With `BaseModel` the only way in is the delimited form,
# e.g. `CLOUDPATH_TIMEOUTS__CLAUDE_HARD_S`.


class ProviderTimeouts(BaseModel):
    """Warning threshold and hard limit per provider, in seconds.

    The UI lets the user continue after the warning threshold; the hard limit
    cancels the call and the caller degrades to a deterministic path.
    """

    gemini_warn_s: float = 5.0
    gemini_hard_s: float = 10.0
    claude_warn_s: float = 8.0
    claude_hard_s: float = 16.0
    # Personalized lessons need more generation time than route selection or
    # recalibration. The frontend keeps rendering a progress warning while
    # these bounded calls complete.
    claude_lesson_warn_s: float = 5.0
    claude_lesson_hard_s: float = 25.0
    minimax_lesson_warn_s: float = 4.0
    minimax_lesson_hard_s: float = 25.0
    # Recalibration also needs enough time to exhaust both providers before
    # returning the deterministic intervention.
    claude_adapt_warn_s: float = 6.0
    claude_adapt_hard_s: float = 25.0
    minimax_adapt_warn_s: float = 5.0
    minimax_adapt_hard_s: float = 25.0
    aws_mcp_warn_s: float = 4.0
    aws_mcp_hard_s: float = 8.0


class SessionBudget(BaseModel):
    """Hard caps per study session, protecting the USD 10 authorized budget."""

    max_interview_questions: int = 6
    # One voice session (one minted token) per interview. The six questions
    # happen inside that session; they are not six token mints.
    max_voice_sessions: int = 1
    # Process-wide cap on minted tokens. A browser can rotate the anonymous
    # session id, so the per-session caps alone cannot protect the budget.
    max_voice_tokens_global: int = 25
    # Route generation is an exactly-once enrichment per anonymous intake.
    # Keep it separate from later Claude-backed learning adaptations.
    max_claude_profile_calls: int = 1
    # The browser controls its anonymous session id, so per-session limits are
    # backed by one process-wide ceiling for demo-scale spend protection.
    max_claude_profile_calls_global: int = 25
    # MiniMax is an alternative profile-route planner with the same bounded
    # cost envelope as Claude. It never shares Claude's counter.
    max_minimax_profile_calls: int = 1
    max_minimax_profile_calls_global: int = 25
    # Lesson providers have independent budgets so a Claude timeout can never
    # consume or block the MiniMax fallback attempt for the same lesson.
    max_claude_lesson_calls: int = 10
    max_minimax_lesson_calls: int = 10
    # Adaptation providers have independent counters so exhausting Claude can
    # never suppress the MiniMax attempt.
    max_claude_adapt_calls: int = 3
    max_minimax_adapt_calls: int = 3
    max_mcp_queries: int = 2
    ttl_seconds: int = 3600


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CLOUDPATH_",
        # Absolute paths: the server runs with cwd `product/api` while the
        # `.env.example` to copy lives at the repository root, so a relative
        # `.env` would silently miss one of the two. Later files win.
        env_file=(REPO_ROOT / ".env", API_DIR / ".env"),
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        # A blank legacy CLOUDPATH_* variable must not mask a populated
        # provider-native alias such as CLAUDE_API_KEY or MINI_MAX_API_KEY.
        env_ignore_empty=True,
        extra="ignore",
        populate_by_name=True,
    )

    environment: Literal["local", "production"] = "local"

    # The frontend deploys separately (Vercel), so the allowed origin is
    # configuration rather than a constant. Local development validates the
    # same code path against the Vite dev server.
    allowed_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # Deterministic mode never contacts a provider. It backs the rehearsed demo
    # and makes the whole judged path runnable offline.
    demo_mode: bool = False

    max_body_bytes: int = 64_000

    anthropic_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "CLOUDPATH_ANTHROPIC_API_KEY",
            "CLAUDE_API_KEY",
        ),
    )
    anthropic_model: str = "claude-sonnet-5"

    minimax_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "CLOUDPATH_MINIMAX_API_KEY",
            "MINI_MAX_API_KEY",
        ),
    )
    minimax_model: str = "MiniMax-M3"
    minimax_base_url: str = "https://api.minimax.io/anthropic"

    gemini_api_key: str | None = None
    # `gemini-live-2.5-flash-preview` was retired; this is the current Live
    # model per the official ephemeral-token guide (2026-07-23).
    gemini_live_model: str = "gemini-3.1-flash-live-preview"

    aws_knowledge_mcp_url: str = "https://knowledge-mcp.global.api.aws"

    timeouts: ProviderTimeouts = Field(default_factory=ProviderTimeouts)
    budget: SessionBudget = Field(default_factory=SessionBudget)

    @property
    def claude_configured(self) -> bool:
        return bool(self.anthropic_api_key) and not self.demo_mode

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key) and not self.demo_mode

    @property
    def minimax_configured(self) -> bool:
        return bool(self.minimax_api_key) and not self.demo_mode

    @property
    def aws_mcp_configured(self) -> bool:
        return bool(self.aws_knowledge_mcp_url) and not self.demo_mode


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
