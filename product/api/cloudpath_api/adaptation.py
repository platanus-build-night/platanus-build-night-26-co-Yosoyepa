"""Two-speed adaptation rules and the gate in front of the cloud diagnosis.

The browser owns learning state: it applies the deterministic matrix locally in
under 300 ms (spec section 8) and animates the result. The backend exists to
decide whether a *cloud* proposal is allowed to touch that map at all. Claude's
`AdaptationDecision` is untrusted input, so every proposal passes
`validate_decision` before a route ever sees it, and a rejected or unreachable
Claude falls back to `deterministic_decision`, which needs nothing but the
matrix.

This module is deliberately pure: it imports only the contract models and the
curated-data types, never FastAPI, an HTTP client, a provider SDK, or the
filesystem. Callers pass the curated data in. That keeps the rules unit-testable
and keeps the judged path free of external dependencies.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence
from enum import StrEnum
from typing import Any

from cloudpath_api.models import (
    AdaptationDecision,
    AdaptationOperation,
    Attempt,
    Confidence,
    InsertNodeOperation,
    LearningNode,
    ReinforceNodeOperation,
    SourceRef,
)
from cloudpath_api.store import AdaptationMatrix, ConfidenceOutcome


class RejectionCode(StrEnum):
    """Stable machine-readable rejection reasons.

    Routes and the frontend branch on these strings, so they are part of the
    contract: rename one only together with its consumers.
    """

    ROUTE_VERSION_MISMATCH = "route_version_mismatch"
    TOO_MANY_OPERATIONS = "too_many_operations"
    UNKNOWN_NODE_ID = "unknown_node_id"
    UNKNOWN_AFTER_NODE_ID = "unknown_after_node_id"
    DUPLICATE_INSERT_NODE_ID = "duplicate_insert_node_id"
    DUPLICATE_OPERATION_TARGET = "duplicate_operation_target"
    INVALID_NODE_ID = "invalid_node_id"
    INVALID_NODE_DURATION = "invalid_node_duration"


class AdaptationRejected(Exception):
    """A cloud proposal was refused. The caller degrades, it does not retry."""

    def __init__(self, code: RejectionCode | str, reason: str) -> None:
        super().__init__(f"{code}: {reason}")
        self.code: str = str(code)
        self.reason: str = reason


def _constraint(model: type[Any], field_name: str, attribute: str) -> Any:
    """Read a pydantic field constraint so bounds cannot drift from the model."""
    for meta in model.model_fields[field_name].metadata:
        value = getattr(meta, attribute, None)
        if value is not None:
            return value
    raise LookupError(f"{model.__name__}.{field_name} has no {attribute} constraint")


MAX_OPERATIONS: int = int(_constraint(AdaptationDecision, "operations", "max_length"))
MAX_SOURCE_REFS: int = int(_constraint(AdaptationDecision, "source_refs", "max_length"))
MIN_NODE_DURATION_MINUTES: int = int(_constraint(LearningNode, "duration_minutes", "ge"))
MAX_NODE_DURATION_MINUTES: int = int(_constraint(LearningNode, "duration_minutes", "le"))
NODE_ID_PATTERN: re.Pattern[str] = re.compile(_constraint(LearningNode, "id", "pattern"))

MAX_DIAGNOSIS_CHARS: int = int(_constraint(AdaptationDecision, "diagnosis", "max_length"))
MAX_RATIONALE_CHARS: int = int(_constraint(AdaptationDecision, "rationale", "max_length"))

# Spanish wording per matrix intervention slug. The curated matrix lives in
# `product/contracts/adaptation-matrix.json`, so an unknown slug must degrade to
# the slug itself rather than fail the fallback the demo depends on.
_INTERVENTION_LABELS: dict[str, str] = {
    "advance": "avanzar al siguiente nodo",
    "avanzar": "avanzar al siguiente nodo",
    "reinforce": "reforzar el nodo actual",
    "reforzar": "reforzar el nodo actual",
    "correct_mental_model": "corregir el modelo mental",
    "corregir_modelo_mental": "corregir el modelo mental",
    "fix_mental_model": "corregir el modelo mental",
    "back_to_prerequisite": "volver al prerrequisito",
    "return_to_prerequisite": "volver al prerrequisito",
    "volver_al_prerrequisito": "volver al prerrequisito",
    "review_prerequisite": "volver al prerrequisito",
}


def _intervention_label(intervention: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", intervention.strip().lower()).strip("_")
    return _INTERVENTION_LABELS.get(slug, intervention.strip())


def apply_matrix(attempt: Attempt, matrix: AdaptationMatrix) -> ConfidenceOutcome:
    """Return the immediate local response for an attempt.

    This mirrors what the browser already computed; the backend recomputes it so
    the deterministic fallback and the cloud path share one source of truth.
    """
    return matrix.lookup(correct=attempt.correct, confidence=attempt.confidence)


def next_route_version(current: int) -> int:
    """Monotonic route version. Only a validated patch may advance it."""
    if current < 1:
        raise ValueError(f"route version must be >= 1, got {current}")
    return current + 1


def is_stale(decision: AdaptationDecision, current_route_version: int) -> bool:
    """True when the decision was computed against an older route version."""
    return decision.request_route_version < current_route_version


def _operation_target(operation: AdaptationOperation) -> str:
    if isinstance(operation, InsertNodeOperation):
        return operation.node.id
    return operation.node_id


def validate_decision(
    decision: AdaptationDecision,
    *,
    request_route_version: int,
    known_node_ids: Collection[str],
) -> AdaptationDecision:
    """Gate a cloud proposal before it may touch the route. Returns it unchanged.

    The five allowed operation types are enforced upstream by the discriminated
    union in `cloudpath_api.models` (`ALLOWED_OPERATIONS`), so an unmodelled
    operation cannot reach this function: parsing already failed. What is left is
    everything the schema cannot express — identity, freshness and coherence
    against the route the request was made for.

    Raises `AdaptationRejected` with a distinct `RejectionCode` for each of:
    a version mismatch (a late patch for an older route version is discarded,
    spec section 8), an operation referencing an unknown node or anchor, an
    `insert_node` whose new id already exists, two operations targeting the same
    node, an inserted node outside the model's duration or id invariants, and
    more operations than the model allows.
    """
    if decision.request_route_version != request_route_version:
        raise AdaptationRejected(
            RejectionCode.ROUTE_VERSION_MISMATCH,
            "decision targets route version "
            f"{decision.request_route_version}, expected {request_route_version}",
        )

    if len(decision.operations) > MAX_OPERATIONS:
        raise AdaptationRejected(
            RejectionCode.TOO_MANY_OPERATIONS,
            f"{len(decision.operations)} operations exceed the limit of {MAX_OPERATIONS}",
        )

    known = set(known_node_ids)
    seen_targets: set[str] = set()

    for operation in decision.operations:
        target = _operation_target(operation)
        if target in seen_targets:
            raise AdaptationRejected(
                RejectionCode.DUPLICATE_OPERATION_TARGET,
                f"two operations target node {target!r}; ordering is ambiguous",
            )
        seen_targets.add(target)

        if isinstance(operation, InsertNodeOperation):
            node = operation.node
            if node.id in known:
                raise AdaptationRejected(
                    RejectionCode.DUPLICATE_INSERT_NODE_ID,
                    f"insert_node would duplicate existing node {node.id!r}",
                )
            # Belt and braces: the model already enforces both invariants, so a
            # failure here means the decision was built bypassing validation.
            if not NODE_ID_PATTERN.fullmatch(node.id):
                raise AdaptationRejected(
                    RejectionCode.INVALID_NODE_ID,
                    f"inserted node id {node.id!r} does not match "
                    f"{NODE_ID_PATTERN.pattern}",
                )
            if not (
                MIN_NODE_DURATION_MINUTES
                <= node.duration_minutes
                <= MAX_NODE_DURATION_MINUTES
            ):
                raise AdaptationRejected(
                    RejectionCode.INVALID_NODE_DURATION,
                    f"inserted node {node.id!r} lasts {node.duration_minutes} min, "
                    f"outside {MIN_NODE_DURATION_MINUTES}-{MAX_NODE_DURATION_MINUTES}",
                )
            if operation.after_node_id not in known:
                raise AdaptationRejected(
                    RejectionCode.UNKNOWN_AFTER_NODE_ID,
                    f"insert_node anchors on unknown node {operation.after_node_id!r}",
                )
            continue

        if operation.node_id not in known:
            raise AdaptationRejected(
                RejectionCode.UNKNOWN_NODE_ID,
                f"{operation.type} references unknown node {operation.node_id!r}",
            )
        after_node_id = getattr(operation, "after_node_id", None)
        if after_node_id is not None and after_node_id not in known:
            raise AdaptationRejected(
                RejectionCode.UNKNOWN_AFTER_NODE_ID,
                f"{operation.type} anchors on unknown node {after_node_id!r}",
            )

    return decision


def deterministic_decision(
    attempt: Attempt,
    *,
    route_version: int,
    outcome: ConfidenceOutcome,
    intervention_node: LearningNode | None = None,
    after_node_id: str | None = None,
    source_refs: list[SourceRef] | None = None,
) -> AdaptationDecision:
    """Build the offline patch from the matrix alone.

    Used when Claude is unconfigured, times out, or returns something
    `validate_decision` refuses. The text says plainly that the explanation comes
    from the local rules, because claiming a cloud diagnosis we did not get would
    be a lie to the learner and to the judges.

    The caller supplies `intervention_node` and `source_refs` (from
    `cloudpath_api.store`) so this module never reads the filesystem. For the
    judged case -- incorrect answer with high confidence -- passing the curated
    `IAM vs KMS` node is what makes the map visibly recalibrate with no external
    dependency.
    """
    label = _intervention_label(outcome.intervention)
    answer_text = "correcta" if outcome.correct else "incorrecta"
    confidence_text = "alta" if outcome.confidence is Confidence.HIGH else "baja"

    diagnosis = (
        f"Diagnóstico local (sin nube): respuesta {answer_text} con confianza "
        f"{confidence_text} en «{attempt.node_id}». Intervención: {label}."
    )
    rationale = (
        "Esta explicación proviene de la matriz determinista de CloudPath, no de "
        "un diagnóstico pedagógico en la nube: el proveedor no estaba disponible "
        "o su propuesta no pasó la validación local. Regla aplicada: respuesta "
        f"{answer_text} con confianza {confidence_text} ajusta el dominio de "
        f"«{attempt.node_id}» en {outcome.mastery_delta:+d} puntos e indica "
        f"{label}."
    )

    operations: list[AdaptationOperation] = [
        ReinforceNodeOperation(
            type="reinforce_node",
            node_id=attempt.node_id,
            mastery_delta=outcome.mastery_delta,
        )
    ]

    needs_correction = not outcome.correct and outcome.confidence is Confidence.HIGH
    # An intervention that is the attempted node itself would collide with the
    # reinforce above, which `validate_decision` rejects as an ambiguous target.
    if needs_correction and intervention_node is not None:
        if intervention_node.id != attempt.node_id:
            operations.append(
                InsertNodeOperation(
                    type="insert_node",
                    node=intervention_node,
                    after_node_id=after_node_id or attempt.node_id,
                )
            )
            rationale += (
                f" Se inserta «{intervention_node.id}» para corregir la confusión "
                "antes del reintento."
            )

    refs: Sequence[SourceRef] = source_refs or ()
    return AdaptationDecision(
        request_route_version=route_version,
        diagnosis=diagnosis[:MAX_DIAGNOSIS_CHARS],
        rationale=rationale[:MAX_RATIONALE_CHARS],
        operations=operations[:MAX_OPERATIONS],
        source_refs=list(refs[:MAX_SOURCE_REFS]),
    )
