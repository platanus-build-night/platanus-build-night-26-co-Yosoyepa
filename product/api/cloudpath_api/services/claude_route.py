"""Validate and hydrate Claude's private route-selection plan.

Claude may select only checked-in blueprint IDs and formats. It never creates
public route nodes, edges, source references, or mastery state.
"""

from __future__ import annotations

import json
from collections import deque

from pydantic import BaseModel, ConfigDict, Field

from cloudpath_api.models import (
    MAX_ROUTE_NODES,
    MIN_ROUTE_NODES,
    Domain,
    LearnerProfile,
    LearningEdge,
    LearningFormat,
    LearningNode,
    NodeStatus,
    ProfileRequest,
    RouteState,
)
from cloudpath_api.store import Blueprint, SourceCatalog


class ClaudeRoutePlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal_summary: str = Field(min_length=1, max_length=300)
    strengths: list[Domain] = Field(default_factory=list, max_length=4)
    gaps: list[Domain] = Field(default_factory=list, max_length=4)
    ordered_node_ids: list[str] = Field(
        min_length=MIN_ROUTE_NODES,
        max_length=MAX_ROUTE_NODES,
    )
    preferred_format_by_node: dict[str, LearningFormat] = Field(
        default_factory=dict,
        max_length=MAX_ROUTE_NODES,
    )


class InvalidClaudeRoutePlan(ValueError):
    """A schema-valid Claude plan violates the curated route graph."""


def build_route_prompt(request: ProfileRequest, blueprint: Blueprint) -> str:
    """Serialize bounded intake data and the only IDs Claude may select."""
    allowed = [
        {
            "id": node.id,
            "domain": node.domain.value,
            "formats": [item.value for item in node.formats],
            "duration_minutes": node.duration_minutes,
            "prerequisites": node.prerequisites,
            "priority": node.priority,
        }
        for node in blueprint.nodes
    ]
    payload = {
        "intake": request.model_dump(mode="json", by_alias=True),
        "allowed_blueprint_nodes": allowed,
    }
    return (
        "Selecciona una ruta prerequisite-closed de 6 a 10 IDs unicos, "
        "ordenada con cada prerrequisito antes de su dependiente. No inventes "
        "IDs, contenido, fuentes ni formatos. Usa solo el JSON permitido.\n"
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    )


def _assert_acyclic(node_ids: list[str], edges: list[LearningEdge]) -> None:
    indegree = {node_id: 0 for node_id in node_ids}
    outgoing: dict[str, list[str]] = {node_id: [] for node_id in node_ids}
    for edge in edges:
        indegree[edge.target] += 1
        outgoing[edge.source].append(edge.target)
    queue = deque(node_id for node_id, degree in indegree.items() if degree == 0)
    consumed = 0
    while queue:
        node_id = queue.popleft()
        consumed += 1
        for target in outgoing[node_id]:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    if consumed != len(node_ids):
        raise InvalidClaudeRoutePlan("cycle")


def hydrate_claude_route(
    plan: ClaudeRoutePlan,
    profile: LearnerProfile,
    blueprint: Blueprint,
    catalog: SourceCatalog,
) -> RouteState:
    """Turn a private ID selection into a fully canonical public route."""
    selected = plan.ordered_node_ids
    if len(selected) != len(set(selected)):
        raise InvalidClaudeRoutePlan("duplicate node")
    by_id = {node.id: node for node in blueprint.nodes}
    if any(node_id not in by_id for node_id in selected):
        raise InvalidClaudeRoutePlan("unknown node")
    positions = {node_id: index for index, node_id in enumerate(selected)}
    if any(node_id not in positions for node_id in plan.preferred_format_by_node):
        raise InvalidClaudeRoutePlan("format key outside selection")

    nodes: list[LearningNode] = []
    edges: list[LearningEdge] = []
    for index, node_id in enumerate(selected):
        candidate = by_id[node_id]
        for prerequisite in candidate.prerequisites:
            if prerequisite not in positions or positions[prerequisite] >= index:
                raise InvalidClaudeRoutePlan("missing or late prerequisite")
            edges.append(LearningEdge(source=prerequisite, target=node_id))
        requested = plan.preferred_format_by_node.get(node_id)
        fallback = next(
            (
                preferred
                for preferred in profile.preferred_formats
                if preferred in candidate.formats
            ),
            candidate.formats[0],
        )
        chosen = requested or fallback
        if chosen not in candidate.formats:
            raise InvalidClaudeRoutePlan("unsupported format")
        nodes.append(
            LearningNode(
                id=candidate.id,
                domain=candidate.domain,
                title=candidate.title,
                format=chosen,
                duration_minutes=candidate.duration_minutes,
                mastery=0,
                status=NodeStatus.IN_PROGRESS if index == 0 else NodeStatus.LOCKED,
                prerequisites=list(candidate.prerequisites),
                source_refs=catalog.for_node(candidate.id),
            )
        )

    _assert_acyclic(selected, edges)
    return RouteState(
        route_version=1,
        nodes=nodes,
        edges=edges,
        active_node_id=selected[0],
    )
