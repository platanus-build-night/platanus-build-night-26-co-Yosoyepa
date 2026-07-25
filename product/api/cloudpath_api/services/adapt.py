"""Deterministic route adaptation.

The browser applies the immediate matrix outcome locally in under 300 ms; this
service is the backend's reproducible answer for the same attempt, built from
the checked-in adaptation matrix alone. It uses the *last* attempt in the
request (the one the learner just made), proposes the curated `IAM vs KMS`
intervention for the judged high-confidence-wrong case, and passes the result
through the same `validate_decision` gate a cloud proposal would face, so the
deterministic and Claude paths share one definition of an allowed patch.

Stateless by construction: it reads curated data and the request body only, so
repeating a request always yields the same response.
"""

from __future__ import annotations

from cloudpath_api.adaptation import (
    apply_matrix,
    deterministic_decision,
    validate_decision,
)
from cloudpath_api.models import AdaptRequest, AdaptResponse
from cloudpath_api.store import (
    load_adaptation_matrix,
    load_intervention_node,
    load_source_catalog,
)


def build_adapt_response(request: AdaptRequest) -> AdaptResponse:
    """Build and gate the deterministic adaptation for the last attempt.

    Raises `AdaptationRejected` (from `validate_decision`) when the request is
    incoherent — for example an attempt on a node that is not part of the route
    the caller declared. The route translates that into a structured 422; it is
    never retried or papered over, because the demo path sends coherent
    requests and anything else is a client bug worth surfacing.
    """
    attempt = request.attempts[-1]
    outcome = apply_matrix(attempt, load_adaptation_matrix())
    intervention_node = load_intervention_node()

    decision = deterministic_decision(
        attempt,
        route_version=request.route_version,
        outcome=outcome,
        intervention_node=intervention_node,
        after_node_id=attempt.node_id,
        source_refs=load_source_catalog().for_node(intervention_node.id),
    )
    validate_decision(
        decision,
        request_route_version=request.route_version,
        known_node_ids=request.node_ids,
    )
    return AdaptResponse(decision=decision, degraded=True, source="deterministic")
