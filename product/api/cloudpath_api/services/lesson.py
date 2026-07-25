"""Deterministic micro-lesson with curated official AWS sources.

The MVP ships the initial `security-iam-fundamentals` lesson and the corrective
`security-iam-vs-kms` lesson. Their content and assessments are checked-in
fixtures; references come from each fixture plus the curated AWS source
catalog, deduplicated by URL so the frontend never shows the same document
twice. The AWS Knowledge MCP is an enrichment for later slices — this path
performs no outbound call.
"""

from __future__ import annotations

from cloudpath_api.models import Lesson, LessonResponse, SourceRef
from cloudpath_api.store import (
    load_lesson,
    load_source_catalog,
)

# `Lesson.source_refs` is capped at five entries by the contract model.
MAX_LESSON_SOURCE_REFS = 5


def _merged_source_refs(lesson: Lesson) -> list[SourceRef]:
    """Fixture references first, then catalog extras, deduplicated by URL."""
    merged: list[SourceRef] = []
    seen_urls: set[str] = set()
    for ref in [
        *lesson.source_refs,
        *load_source_catalog().for_node(lesson.node_id),
    ]:
        url = str(ref.url)
        if url in seen_urls:
            continue
        seen_urls.add(url)
        merged.append(ref)
    return merged[:MAX_LESSON_SOURCE_REFS]


def build_lesson(node_id: str) -> Lesson | None:
    """Return the curated lesson, or `None` for a node the MVP does not teach.

    `None` (not an exception) is the signal for the route to answer with the
    structured 404: an unknown node is a normal client outcome, not a failure.
    """
    lesson = load_lesson(node_id)
    if lesson is None:
        return None
    lesson = lesson.model_copy(deep=True)
    lesson.source_refs = _merged_source_refs(lesson)
    return lesson


def build_lesson_response(node_id: str) -> LessonResponse | None:
    """The deterministic `/lesson` answer; `source` names where content came from."""
    lesson = build_lesson(node_id)
    if lesson is None:
        return None
    return LessonResponse(lesson=lesson, degraded=True, source="local_catalog")
