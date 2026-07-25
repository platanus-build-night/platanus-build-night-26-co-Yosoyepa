"""The integration boundary must stay in sync across the two repositories."""

from __future__ import annotations

import typing

import pytest

from cloudpath_api.contracts import diff_schemas
from cloudpath_api.models import (
    ALLOWED_OPERATIONS,
    MAX_ROUTE_NODES,
    MIN_ROUTE_NODES,
    AdaptationOperation,
    Confidence,
)
from cloudpath_api.store import (
    LESSON_FIXTURES,
    load_adaptation_matrix,
    load_all,
    load_blueprint,
    load_demo_route,
    load_intervention_node,
    load_lesson,
    load_source_catalog,
)


def test_checked_in_schemas_match_the_models() -> None:
    problems = diff_schemas()
    assert problems == [], (
        "product/contracts/schemas drifted from cloudpath_api.models; "
        "run `uv run cloudpath-contracts --write`. " + "; ".join(problems)
    )


def test_allowed_operations_match_the_discriminated_union() -> None:
    annotated_union = typing.get_args(AdaptationOperation)[0]
    literals = {
        typing.get_args(member.model_fields["type"].annotation)[0]
        for member in typing.get_args(annotated_union)
    }
    assert literals == set(ALLOWED_OPERATIONS)


def test_curated_contract_data_loads() -> None:
    load_all()


def test_adaptation_matrix_covers_every_outcome() -> None:
    matrix = load_adaptation_matrix()
    seen = {(cell.correct, cell.confidence) for cell in matrix.outcomes}
    assert seen == {
        (correct, confidence)
        for correct in (True, False)
        for confidence in Confidence
    }
    # Incorrect with high confidence is the strongest negative signal; it must
    # penalize mastery more than the low-confidence miss.
    assert matrix.lookup(correct=False, confidence=Confidence.HIGH).mastery_delta < (
        matrix.lookup(correct=False, confidence=Confidence.LOW).mastery_delta
    )
    assert matrix.lookup(correct=True, confidence=Confidence.HIGH).mastery_delta > 0


def test_blueprint_ids_are_unique_and_prerequisites_resolve() -> None:
    blueprint = load_blueprint()
    ids = [node.id for node in blueprint.nodes]
    assert len(ids) == len(set(ids)), "blueprint node ids must be unique"
    known = set(ids)
    for node in blueprint.nodes:
        missing = [dep for dep in node.prerequisites if dep not in known]
        assert not missing, f"{node.id} has unknown prerequisites {missing}"


def test_demo_route_is_within_the_judged_node_range() -> None:
    route = load_demo_route()
    assert MIN_ROUTE_NODES <= len(route.nodes) <= MAX_ROUTE_NODES
    node_ids = {node.id for node in route.nodes}
    for edge in route.edges:
        assert edge.source in node_ids
        assert edge.target in node_ids
    if route.active_node_id is not None:
        assert route.active_node_id in node_ids


@pytest.mark.parametrize("node_id", sorted(LESSON_FIXTURES))
def test_demo_lessons_cite_an_official_aws_source(node_id: str) -> None:
    lesson = load_lesson(node_id)
    assert lesson is not None
    assert lesson.node_id == node_id
    assert lesson.source_refs, "the judged micro-lesson must cite a source"
    for ref in lesson.source_refs:
        assert ref.url.host is not None
        assert ref.url.host.endswith("amazon.com") or ref.url.host.endswith("aws.amazon.com")
    question = lesson.question
    assert 0 <= question.correct_option_index < len(question.options)


def test_intervention_node_is_not_already_on_the_demo_route() -> None:
    """The demo inserts `IAM vs KMS`; it must start absent from the route."""
    route = load_demo_route()
    intervention = load_intervention_node()
    assert intervention.id not in {node.id for node in route.nodes}


@pytest.mark.parametrize("node_id", sorted(LESSON_FIXTURES))
def test_source_catalog_covers_the_demonstrable_lesson(node_id: str) -> None:
    catalog = load_source_catalog()
    assert catalog.for_node(node_id), f"catalog has no fallback source for {node_id}"
