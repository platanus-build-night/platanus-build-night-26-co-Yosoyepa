"""Provider-enriched route adaptation with canonical server hydration."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from cloudpath_api.adaptation import (
    AdaptationRejected,
    RejectionCode,
    apply_matrix,
    deterministic_decision,
    validate_decision,
)
from cloudpath_api.config import Settings
from cloudpath_api.models import (
    AdaptationDecision,
    AdaptationOperation,
    AdaptRequest,
    AdaptResponse,
    InsertNodeOperation,
    LearningFormat,
    LearningNode,
    NodeStatus,
    ProviderName,
    ReinforceNodeOperation,
    SourceRef,
)
from cloudpath_api.providers.base import ProviderOutcome
from cloudpath_api.providers.claude_adapt import (
    AdaptationDraft,
    InsertNodeDraft,
    ReinforceNodeDraft,
    generate_claude_adaptation,
)
from cloudpath_api.providers.minimax_adapt import generate_minimax_adaptation
from cloudpath_api.store import (
    Blueprint,
    SourceCatalog,
    load_adaptation_matrix,
    load_blueprint,
    load_intervention_node,
    load_source_catalog,
)

AdaptationPlanner = Callable[
    [Settings, AdaptRequest, Blueprint, SourceCatalog],
    Awaitable[ProviderOutcome[AdaptationDraft]],
]
ProviderAllowance = Callable[[], bool]

logger = logging.getLogger("cloudpath.adapt")


def _deny_provider() -> bool:
    return False


def _source_refs(
    node_ids: list[str],
    catalog: SourceCatalog,
) -> list[SourceRef]:
    refs: list[SourceRef] = []
    seen: set[str] = set()
    for node_id in node_ids:
        for ref in catalog.for_node(node_id):
            url = str(ref.url)
            if url in seen:
                continue
            seen.add(url)
            refs.append(ref)
            if len(refs) == 5:
                return refs
    return refs


def _format_for(
    requested: LearningFormat | None,
    candidate_formats: list[LearningFormat],
    profile_formats: list[LearningFormat],
) -> LearningFormat:
    if requested is not None:
        if requested not in candidate_formats:
            raise ValueError("provider selected an unsupported canonical format")
        return requested
    return next(
        (
            preferred
            for preferred in profile_formats
            if preferred in candidate_formats
        ),
        candidate_formats[0],
    )


def _hydrate_provider_draft(
    draft: AdaptationDraft,
    request: AdaptRequest,
    blueprint: Blueprint,
    catalog: SourceCatalog,
    *,
    provider: str,
) -> AdaptationDecision:
    """Convert private ID-only operations into public canonical operations."""
    route_ids = set(request.node_ids)
    candidates = {node.id: node for node in blueprint.nodes}
    operations: list[AdaptationOperation] = []
    evidence_node_ids = [request.attempts[-1].node_id]
    seen_targets: set[str] = set()
    rejected_count = 0

    def reject(category: str) -> None:
        nonlocal rejected_count
        rejected_count += 1
        # Keep the category in the rendered message because Railway's default
        # formatter does not retain ``LogRecord.extra`` fields. Never include
        # draft text, provider payloads, prompts, or learner input here.
        logger.warning(
            "adapt draft operation rejected provider=%s category=%s",
            provider,
            category,
        )

    for operation in draft.operations:
        if isinstance(operation, ReinforceNodeDraft):
            if operation.node_id not in route_ids:
                reject("reinforce_unknown_node")
                continue
            if operation.node_id in seen_targets:
                reject("duplicate_operation_target")
                continue
            try:
                hydrated = ReinforceNodeOperation(
                    type="reinforce_node",
                    node_id=operation.node_id,
                    mastery_delta=operation.mastery_delta,
                )
            except ValueError:
                reject("reinforce_invalid")
                continue
            operations.append(hydrated)
            seen_targets.add(operation.node_id)
            evidence_node_ids.append(operation.node_id)
            continue

        if not isinstance(operation, InsertNodeDraft):
            reject("unsupported_operation")
            continue
        candidate = candidates.get(operation.node_id)
        if candidate is None:
            reject("insert_unknown_candidate")
            continue
        if candidate.id in route_ids:
            reject("insert_existing_node")
            continue
        if candidate.id in seen_targets:
            reject("duplicate_operation_target")
            continue
        if operation.after_node_id not in route_ids:
            reject("insert_unknown_anchor")
            continue
        if not set(candidate.prerequisites).issubset(route_ids):
            reject("insert_missing_prerequisites")
            continue

        try:
            node = LearningNode(
                id=candidate.id,
                domain=candidate.domain,
                title=candidate.title,
                format=_format_for(
                    operation.preferred_format,
                    candidate.formats,
                    request.profile.preferred_formats,
                ),
                duration_minutes=candidate.duration_minutes,
                mastery=0,
                status=NodeStatus.AVAILABLE,
                prerequisites=list(candidate.prerequisites),
                source_refs=catalog.for_node(candidate.id),
            )
            hydrated = InsertNodeOperation(
                type="insert_node",
                node=node,
                after_node_id=operation.after_node_id,
            )
        except ValueError:
            reject("insert_invalid_format_or_model")
            continue
        operations.append(hydrated)
        seen_targets.add(candidate.id)
        evidence_node_ids.append(candidate.id)

    if not operations:
        logger.warning(
            "adapt draft rejected provider=%s category=no_valid_operations",
            provider,
        )
        raise ValueError("provider draft has no valid operations")

    diagnosis = draft.diagnosis
    rationale = draft.rationale
    if rejected_count:
        attempt_node_id = request.attempts[-1].node_id
        accepted_changes: list[str] = []
        for operation in operations:
            if isinstance(operation, ReinforceNodeOperation):
                accepted_changes.append(
                    f"reforzar «{operation.node_id}» "
                    f"({operation.mastery_delta:+d} dominio)"
                )
            else:
                accepted_changes.append(
                    f"insertar «{operation.node.id}» después de "
                    f"«{operation.after_node_id}»"
                )
        diagnosis = (
            "La evidencia reciente requiere ajustar de forma segura "
            f"«{attempt_node_id}»."
        )
        rationale = (
            "CloudPath descartó cambios no seguros y conservará únicamente "
            "la adaptación validada: "
            + "; ".join(accepted_changes)
            + "."
        )
        logger.warning(
            "adapt draft partially accepted provider=%s "
            "category=invalid_operations_discarded accepted=%d rejected=%d",
            provider,
            len(operations),
            rejected_count,
        )

    try:
        decision = AdaptationDecision(
            request_route_version=request.route_version,
            diagnosis=diagnosis,
            rationale=rationale,
            operations=operations,
            source_refs=_source_refs(evidence_node_ids, catalog),
        )
        return validate_decision(
            decision,
            request_route_version=request.route_version,
            known_node_ids=request.node_ids,
        )
    except AdaptationRejected as error:
        logger.warning(
            "adapt draft rejected provider=%s category=decision_%s",
            provider,
            error.code,
        )
        raise
    except ValueError:
        logger.warning(
            "adapt draft rejected provider=%s category=decision_model_invalid",
            provider,
        )
        raise


def _validate_request(
    request: AdaptRequest,
    blueprint: Blueprint,
) -> None:
    """Reject non-canonical route claims before spending provider budget."""
    blueprint_ids = {node.id for node in blueprint.nodes}
    unknown_route_ids = set(request.node_ids) - blueprint_ids
    if unknown_route_ids:
        unknown = sorted(unknown_route_ids)[0]
        raise AdaptationRejected(
            RejectionCode.UNKNOWN_NODE_ID,
            f"route contains node outside canonical blueprint: {unknown!r}",
        )
    attempt_node_id = request.attempts[-1].node_id
    if attempt_node_id not in request.node_ids:
        raise AdaptationRejected(
            RejectionCode.UNKNOWN_NODE_ID,
            f"latest attempt references unknown route node: {attempt_node_id!r}",
        )


def _deterministic_response(
    request: AdaptRequest,
    blueprint: Blueprint,
    catalog: SourceCatalog,
) -> AdaptResponse:
    """Build the offline answer and use IAM correction only when route-safe."""
    _validate_request(request, blueprint)

    attempt = request.attempts[-1]
    outcome = apply_matrix(attempt, load_adaptation_matrix())
    intervention = load_intervention_node()
    can_use_intervention = set(intervention.prerequisites).issubset(
        request.node_ids
    )
    decision = deterministic_decision(
        attempt,
        route_version=request.route_version,
        outcome=outcome,
        intervention_node=intervention if can_use_intervention else None,
        after_node_id=attempt.node_id,
        source_refs=(
            catalog.for_node(intervention.id)
            if can_use_intervention
            else catalog.for_node(attempt.node_id)
        ),
    )
    validate_decision(
        decision,
        request_route_version=request.route_version,
        known_node_ids=request.node_ids,
    )
    return AdaptResponse(
        decision=decision,
        degraded=True,
        source="deterministic",
    )


async def build_adapt_response(
    request: AdaptRequest,
    *,
    settings: Settings,
    allow_claude: ProviderAllowance = _deny_provider,
    allow_minimax: ProviderAllowance = _deny_provider,
    claude_planner: AdaptationPlanner = generate_claude_adaptation,
    minimax_planner: AdaptationPlanner = generate_minimax_adaptation,
) -> AdaptResponse:
    """Return the first valid cloud draft or the validated local fallback."""
    blueprint = load_blueprint()
    catalog = load_source_catalog()
    _validate_request(request, blueprint)

    if settings.claude_configured and allow_claude():
        outcome = await claude_planner(settings, request, blueprint, catalog)
        if outcome.value is not None:
            try:
                decision = _hydrate_provider_draft(
                    outcome.value,
                    request,
                    blueprint,
                    catalog,
                    provider=ProviderName.CLAUDE.value,
                )
            except (AdaptationRejected, ValueError):
                pass
            else:
                return AdaptResponse(
                    decision=decision,
                    degraded=False,
                    source=ProviderName.CLAUDE.value,
                )

    if settings.minimax_configured and allow_minimax():
        outcome = await minimax_planner(settings, request, blueprint, catalog)
        if outcome.value is not None:
            try:
                decision = _hydrate_provider_draft(
                    outcome.value,
                    request,
                    blueprint,
                    catalog,
                    provider=ProviderName.MINIMAX.value,
                )
            except (AdaptationRejected, ValueError):
                pass
            else:
                return AdaptResponse(
                    decision=decision,
                    degraded=False,
                    source=ProviderName.MINIMAX.value,
                )

    return _deterministic_response(request, blueprint, catalog)
