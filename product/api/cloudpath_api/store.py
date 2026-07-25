"""Loader for the curated data in `product/contracts`.

The blueprint, the demonstrable micro-lesson, the AWS source catalog, and the
demo fixtures are checked-in data, not generated content. They are the reason
the judged path runs with no external dependency. This module is the only place
that reads them, and it validates every file against the contract models so a
malformed fixture fails loudly at startup instead of mid-demo.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, TypeAdapter

from cloudpath_api.config import CATALOG_DIR, CONTRACTS_DIR, FIXTURES_DIR
from cloudpath_api.models import (
    Attempt,
    Confidence,
    Contract,
    Domain,
    LearnerProfile,
    LearningFormat,
    LearningNode,
    Lesson,
    RouteState,
    SourceRef,
)

LESSON_FIXTURES = {
    "security-iam-fundamentals": "iam-fundamentals-lesson.json",
    "security-iam-vs-kms": "iam-vs-kms-lesson.json",
}


class ContractDataError(RuntimeError):
    """A curated contract file is missing or does not match the models."""


class BlueprintNode(Contract):
    """A candidate node in the Cloud Practitioner study blueprint.

    `formats` lists the alternatives a `replace_format` operation may pick from,
    so format swaps stay inside curated content instead of inventing material.
    """

    id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9-]*$")
    domain: Domain
    title: str = Field(min_length=1, max_length=120)
    formats: list[LearningFormat] = Field(min_length=1, max_length=4)
    duration_minutes: int = Field(ge=3, le=45)
    prerequisites: list[str] = Field(default_factory=list, max_length=6)
    priority: int = Field(ge=0, le=100)


class Blueprint(Contract):
    certification: str = Field(min_length=1)
    nodes: list[BlueprintNode] = Field(min_length=10, max_length=40)


class ConfidenceOutcome(Contract):
    """One cell of the deterministic two-speed matrix."""

    correct: bool
    confidence: Confidence
    mastery_delta: int = Field(ge=-30, le=30)
    intervention: str = Field(min_length=1, max_length=80)


class AdaptationMatrix(Contract):
    outcomes: list[ConfidenceOutcome] = Field(min_length=4, max_length=4)

    def lookup(self, *, correct: bool, confidence: Confidence) -> ConfidenceOutcome:
        for outcome in self.outcomes:
            if outcome.correct is correct and outcome.confidence is confidence:
                return outcome
        raise ContractDataError(
            f"adaptation matrix has no cell for correct={correct} confidence={confidence}"
        )


class SourceCatalog(Contract):
    """Curated official AWS references, keyed by node id."""

    sources: dict[str, list[SourceRef]]

    def for_node(self, node_id: str) -> list[SourceRef]:
        return list(self.sources.get(node_id, ()))


class DemoTranscript(Contract):
    transcript: str = Field(min_length=1, max_length=8000)


def _read_json(path: Path) -> Any:
    if not path.exists():
        raise ContractDataError(f"missing contract file: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ContractDataError(f"invalid JSON in {path}: {error}") from error


def _load(path: Path, adapter: TypeAdapter[Any]) -> Any:
    try:
        return adapter.validate_python(_read_json(path))
    except ContractDataError:
        raise
    except Exception as error:  # noqa: BLE001 - surface the file that failed
        raise ContractDataError(f"{path} does not match its contract: {error}") from error


@lru_cache(maxsize=1)
def load_blueprint() -> Blueprint:
    return _load(CONTRACTS_DIR / "blueprint.json", TypeAdapter(Blueprint))


@lru_cache(maxsize=1)
def load_adaptation_matrix() -> AdaptationMatrix:
    return _load(CONTRACTS_DIR / "adaptation-matrix.json", TypeAdapter(AdaptationMatrix))


@lru_cache(maxsize=1)
def load_source_catalog() -> SourceCatalog:
    return _load(CATALOG_DIR / "aws-sources.json", TypeAdapter(SourceCatalog))


@lru_cache(maxsize=1)
def load_demo_profile() -> LearnerProfile:
    return _load(FIXTURES_DIR / "demo-profile.json", TypeAdapter(LearnerProfile))


@lru_cache(maxsize=1)
def load_demo_transcript() -> DemoTranscript:
    return _load(FIXTURES_DIR / "demo-transcript.json", TypeAdapter(DemoTranscript))


@lru_cache(maxsize=1)
def load_demo_route() -> RouteState:
    return _load(FIXTURES_DIR / "demo-route.json", TypeAdapter(RouteState))


@lru_cache(maxsize=2)
def load_lesson(node_id: str) -> Lesson | None:
    filename = LESSON_FIXTURES.get(node_id)
    if filename is None:
        return None
    return _load(FIXTURES_DIR / filename, TypeAdapter(Lesson))


@lru_cache(maxsize=1)
def load_demo_attempt() -> Attempt:
    return _load(
        FIXTURES_DIR / "high-confidence-wrong-attempt.json", TypeAdapter(Attempt)
    )


@lru_cache(maxsize=1)
def load_intervention_node() -> LearningNode:
    return _load(
        FIXTURES_DIR / "iam-vs-kms-intervention.json", TypeAdapter(LearningNode)
    )


def load_all() -> None:
    """Validate every curated file. Called at startup so failures are loud."""
    load_blueprint()
    load_adaptation_matrix()
    load_source_catalog()
    load_demo_profile()
    load_demo_transcript()
    load_demo_route()
    for node_id in LESSON_FIXTURES:
        load_lesson(node_id)
    load_demo_attempt()
    load_intervention_node()
