"""Tests for the deterministic matrix and the cloud-proposal gate.

Everything is constructed inline: no fixture files, no TestClient, no providers.
`cloudpath_api.adaptation` is the security boundary in front of an untrusted
Claude response, so its rules must be provable on their own.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from cloudpath_api.adaptation import (
    AdaptationRejected,
    apply_matrix,
    deterministic_decision,
    is_stale,
    next_route_version,
    validate_decision,
)
from cloudpath_api.models import (
    AdaptationDecision,
    Attempt,
    Confidence,
    Domain,
    InsertNodeOperation,
    LearningFormat,
    LearningNode,
    NodeStatus,
    ReinforceNodeOperation,
    ReorderAfterOperation,
    UnlockNodeOperation,
)
from cloudpath_api.store import AdaptationMatrix, ConfidenceOutcome

NODE_ID = "security-shared-responsibility"
INTERVENTION_ID = "security-iam-vs-kms"


def make_node(
    node_id: str = NODE_ID,
    *,
    duration_minutes: int = 10,
    mastery: int = 40,
) -> LearningNode:
    return LearningNode(
        id=node_id,
        domain=Domain.SECURITY_AND_COMPLIANCE,
        title="Modelo de responsabilidad compartida",
        format=LearningFormat.TEXT,
        duration_minutes=duration_minutes,
        mastery=mastery,
        status=NodeStatus.AVAILABLE,
    )


def make_attempt(
    *,
    correct: bool,
    confidence: Confidence,
    node_id: str = NODE_ID,
) -> Attempt:
    return Attempt(
        node_id=node_id,
        answer="IAM cifra los datos en reposo",
        correct=correct,
        confidence=confidence,
        response_time_ms=4200,
        hints_used=0,
        created_at=datetime(2026, 7, 24, 12, 0, tzinfo=UTC),
    )


def make_matrix() -> AdaptationMatrix:
    """The four cells of spec section 8."""
    return AdaptationMatrix(
        outcomes=[
            ConfidenceOutcome(
                correct=True,
                confidence=Confidence.HIGH,
                mastery_delta=12,
                intervention="advance",
            ),
            ConfidenceOutcome(
                correct=True,
                confidence=Confidence.LOW,
                mastery_delta=8,
                intervention="reinforce",
            ),
            ConfidenceOutcome(
                correct=False,
                confidence=Confidence.HIGH,
                mastery_delta=-15,
                intervention="correct_mental_model",
            ),
            ConfidenceOutcome(
                correct=False,
                confidence=Confidence.LOW,
                mastery_delta=-8,
                intervention="back_to_prerequisite",
            ),
        ]
    )


def make_decision(
    *operations: object,
    route_version: int = 3,
) -> AdaptationDecision:
    return AdaptationDecision(
        request_route_version=route_version,
        diagnosis="Confusión entre control de acceso y cifrado.",
        rationale="El intento falló con confianza alta sobre permisos y claves.",
        operations=list(operations),  # type: ignore[arg-type]
    )


# --- immediate local response ---------------------------------------------


@pytest.mark.parametrize(
    ("correct", "confidence", "expected_delta", "expected_intervention"),
    [
        (True, Confidence.HIGH, 12, "advance"),
        (True, Confidence.LOW, 8, "reinforce"),
        (False, Confidence.HIGH, -15, "correct_mental_model"),
        (False, Confidence.LOW, -8, "back_to_prerequisite"),
    ],
)
def test_apply_matrix_covers_every_cell(
    correct: bool,
    confidence: Confidence,
    expected_delta: int,
    expected_intervention: str,
) -> None:
    outcome = apply_matrix(
        make_attempt(correct=correct, confidence=confidence), make_matrix()
    )
    assert outcome.mastery_delta == expected_delta
    assert outcome.intervention == expected_intervention


def test_next_route_version_increments() -> None:
    assert next_route_version(1) == 2
    assert next_route_version(next_route_version(7)) == 9


# --- gate: accepted proposals ---------------------------------------------


def test_validate_decision_accepts_well_formed_proposal() -> None:
    decision = make_decision(
        ReinforceNodeOperation(
            type="reinforce_node", node_id=NODE_ID, mastery_delta=-15
        ),
        InsertNodeOperation(
            type="insert_node",
            node=make_node(INTERVENTION_ID),
            after_node_id=NODE_ID,
        ),
        UnlockNodeOperation(type="unlock_node", node_id="billing-free-tier"),
    )

    result = validate_decision(
        decision,
        request_route_version=3,
        known_node_ids=[NODE_ID, "billing-free-tier"],
    )

    assert result is decision


# --- gate: one test per rejection code ------------------------------------


def test_rejects_route_version_mismatch() -> None:
    decision = make_decision(
        UnlockNodeOperation(type="unlock_node", node_id=NODE_ID), route_version=2
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(decision, request_route_version=3, known_node_ids=[NODE_ID])
    assert error.value.code == "route_version_mismatch"


def test_rejects_unknown_node_id() -> None:
    decision = make_decision(
        ReinforceNodeOperation(
            type="reinforce_node", node_id="ghost-node", mastery_delta=5
        )
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(decision, request_route_version=3, known_node_ids=[NODE_ID])
    assert error.value.code == "unknown_node_id"


def test_rejects_unknown_after_node_id_on_reorder() -> None:
    decision = make_decision(
        ReorderAfterOperation(
            type="reorder_after", node_id=NODE_ID, after_node_id="ghost-node"
        )
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(decision, request_route_version=3, known_node_ids=[NODE_ID])
    assert error.value.code == "unknown_after_node_id"


def test_rejects_unknown_after_node_id_on_insert() -> None:
    decision = make_decision(
        InsertNodeOperation(
            type="insert_node",
            node=make_node(INTERVENTION_ID),
            after_node_id="ghost-node",
        )
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(decision, request_route_version=3, known_node_ids=[NODE_ID])
    assert error.value.code == "unknown_after_node_id"


def test_rejects_insert_of_already_known_node() -> None:
    decision = make_decision(
        InsertNodeOperation(
            type="insert_node",
            node=make_node(INTERVENTION_ID),
            after_node_id=NODE_ID,
        )
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(
            decision,
            request_route_version=3,
            known_node_ids=[NODE_ID, INTERVENTION_ID],
        )
    assert error.value.code == "duplicate_insert_node_id"


def test_rejects_two_operations_on_the_same_node() -> None:
    decision = make_decision(
        ReinforceNodeOperation(
            type="reinforce_node", node_id=NODE_ID, mastery_delta=-15
        ),
        UnlockNodeOperation(type="unlock_node", node_id=NODE_ID),
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(decision, request_route_version=3, known_node_ids=[NODE_ID])
    assert error.value.code == "duplicate_operation_target"


def test_rejects_more_operations_than_the_model_allows() -> None:
    # `model_construct` bypasses pydantic on purpose: the gate must hold even if
    # a decision reaches it without having been validated by the model.
    decision = AdaptationDecision.model_construct(
        request_route_version=3,
        diagnosis="d",
        rationale="r",
        operations=[
            UnlockNodeOperation(type="unlock_node", node_id=f"node-{index}")
            for index in range(5)
        ],
        source_refs=[],
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(
            decision,
            request_route_version=3,
            known_node_ids=[f"node-{index}" for index in range(5)],
        )
    assert error.value.code == "too_many_operations"


def test_rejects_inserted_node_with_out_of_range_duration() -> None:
    node = make_node(INTERVENTION_ID).model_copy(update={"duration_minutes": 90})
    decision = make_decision(
        InsertNodeOperation(
            type="insert_node", node=node, after_node_id=NODE_ID
        )
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(decision, request_route_version=3, known_node_ids=[NODE_ID])
    assert error.value.code == "invalid_node_duration"


def test_rejects_inserted_node_with_malformed_id() -> None:
    node = make_node(INTERVENTION_ID).model_copy(update={"id": "../../etc/passwd"})
    decision = make_decision(
        InsertNodeOperation(
            type="insert_node", node=node, after_node_id=NODE_ID
        )
    )
    with pytest.raises(AdaptationRejected) as error:
        validate_decision(decision, request_route_version=3, known_node_ids=[NODE_ID])
    assert error.value.code == "invalid_node_id"


# --- staleness -------------------------------------------------------------


def test_is_stale_only_for_older_versions() -> None:
    decision = make_decision(
        UnlockNodeOperation(type="unlock_node", node_id=NODE_ID), route_version=2
    )
    assert is_stale(decision, 3) is True
    assert is_stale(decision, 2) is False


# --- deterministic fallback ------------------------------------------------


def test_deterministic_decision_inserts_the_curated_intervention() -> None:
    matrix = make_matrix()
    attempt = make_attempt(correct=False, confidence=Confidence.HIGH)
    outcome = apply_matrix(attempt, matrix)

    decision = deterministic_decision(
        attempt,
        route_version=3,
        outcome=outcome,
        intervention_node=make_node(INTERVENTION_ID, duration_minutes=8, mastery=0),
    )

    assert decision.request_route_version == 3
    types = [operation.type for operation in decision.operations]
    assert types == ["reinforce_node", "insert_node"]
    reinforce, insert = decision.operations
    assert isinstance(reinforce, ReinforceNodeOperation)
    assert reinforce.node_id == NODE_ID
    assert reinforce.mastery_delta == -15
    assert isinstance(insert, InsertNodeOperation)
    assert insert.node.id == INTERVENTION_ID
    assert insert.after_node_id == NODE_ID
    # The fallback must survive its own gate.
    assert (
        validate_decision(
            decision, request_route_version=3, known_node_ids=[NODE_ID]
        )
        is decision
    )


def test_deterministic_decision_explains_it_is_local_and_in_spanish() -> None:
    attempt = make_attempt(correct=False, confidence=Confidence.HIGH)
    decision = deterministic_decision(
        attempt,
        route_version=1,
        outcome=apply_matrix(attempt, make_matrix()),
        intervention_node=make_node(INTERVENTION_ID),
    )

    assert "local" in decision.diagnosis.lower()
    assert "determinista" in decision.rationale
    assert "nube" in decision.rationale
    assert "corregir el modelo mental" in decision.diagnosis


def test_deterministic_decision_without_intervention_node_only_reinforces() -> None:
    attempt = make_attempt(correct=False, confidence=Confidence.HIGH)
    decision = deterministic_decision(
        attempt,
        route_version=4,
        outcome=apply_matrix(attempt, make_matrix()),
    )

    assert [operation.type for operation in decision.operations] == ["reinforce_node"]
    validate_decision(decision, request_route_version=4, known_node_ids=[NODE_ID])


def test_deterministic_decision_respects_explicit_anchor() -> None:
    attempt = make_attempt(correct=False, confidence=Confidence.HIGH)
    decision = deterministic_decision(
        attempt,
        route_version=2,
        outcome=apply_matrix(attempt, make_matrix()),
        intervention_node=make_node(INTERVENTION_ID),
        after_node_id="cloud-concepts-intro",
    )

    insert = decision.operations[1]
    assert isinstance(insert, InsertNodeOperation)
    assert insert.after_node_id == "cloud-concepts-intro"
    validate_decision(
        decision,
        request_route_version=2,
        known_node_ids=[NODE_ID, "cloud-concepts-intro"],
    )


def test_deterministic_decision_for_correct_high_does_not_insert() -> None:
    attempt = make_attempt(correct=True, confidence=Confidence.HIGH)
    decision = deterministic_decision(
        attempt,
        route_version=5,
        outcome=apply_matrix(attempt, make_matrix()),
        intervention_node=make_node(INTERVENTION_ID),
    )

    assert [operation.type for operation in decision.operations] == ["reinforce_node"]
    reinforce = decision.operations[0]
    assert isinstance(reinforce, ReinforceNodeOperation)
    assert reinforce.mastery_delta == 12
    validate_decision(decision, request_route_version=5, known_node_ids=[NODE_ID])
