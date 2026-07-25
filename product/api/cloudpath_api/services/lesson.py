"""Provider-enriched lessons hydrated with server-owned AWS references."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from cloudpath_api.config import Settings
from cloudpath_api.models import (
    AssessmentQuestion,
    LearnerProfile,
    LearningFormat,
    Lesson,
    LessonRequest,
    LessonResponse,
    ProviderName,
    SourceRef,
)
from cloudpath_api.providers.base import ProviderOutcome
from cloudpath_api.providers.claude_lesson import (
    LessonDraft,
    generate_claude_lesson,
)
from cloudpath_api.providers.minimax_lesson import generate_minimax_lesson
from cloudpath_api.store import (
    BlueprintNode,
    load_blueprint,
    load_demo_profile,
    load_lesson,
    load_source_catalog,
)

MAX_LESSON_SOURCE_REFS = 5

LessonPlanner = Callable[
    [Settings, BlueprintNode, list[SourceRef], LearnerProfile],
    Awaitable[ProviderOutcome[LessonDraft]],
]
ProviderAllowance = Callable[[], bool]


def _deny_provider() -> bool:
    return False


def _find_node(node_id: str) -> BlueprintNode | None:
    return next(
        (node for node in load_blueprint().nodes if node.id == node_id),
        None,
    )


def _source_refs(node_id: str) -> list[SourceRef]:
    fixture = load_lesson(node_id)
    fixture_refs = fixture.source_refs if fixture is not None else []
    merged: list[SourceRef] = []
    seen_urls: set[str] = set()
    for ref in [*fixture_refs, *load_source_catalog().for_node(node_id)]:
        url = str(ref.url)
        if url in seen_urls:
            continue
        seen_urls.add(url)
        merged.append(ref)
    return merged[:MAX_LESSON_SOURCE_REFS]


def _format_for(node: BlueprintNode, profile: LearnerProfile) -> LearningFormat:
    return next(
        (
            preferred
            for preferred in profile.preferred_formats
            if preferred in node.formats
        ),
        node.formats[0],
    )


def _generic_activity(format: LearningFormat, title: str) -> str:
    if format is LearningFormat.PRACTICE:
        return (
            f"Abre la fuente oficial de {title}, identifica un caso de uso y "
            "escribe una decisión que tomarías en un escenario CLF-C02."
        )
    if format is LearningFormat.VIDEO:
        return (
            f"Revisa el recurso oficial de {title} y anota tres conceptos: "
            "qué resuelve, cuándo se usa y con qué servicio se relaciona."
        )
    if format is LearningFormat.ORAL_EXPLANATION:
        return (
            f"Explica {title} en 60 segundos: definición, beneficio y un "
            "ejemplo. Contrasta tu explicación con la fuente oficial."
        )
    return (
        f"Lee la fuente oficial de {title}, resume la idea principal en tres "
        "líneas y registra una duda para repasar."
    )


def _local_lesson(node: BlueprintNode, profile: LearnerProfile) -> Lesson:
    fixture = load_lesson(node.id)
    if fixture is not None:
        lesson = fixture.model_copy(deep=True)
        lesson.source_refs = _source_refs(node.id)
        return lesson

    chosen_format = _format_for(node, profile)
    return Lesson(
        node_id=node.id,
        title=node.title,
        format=chosen_format,
        content=(
            f"Objetivo de estudio: comprender {node.title}. Usa las fuentes "
            "oficiales adjuntas para reconocer su propósito, sus conceptos "
            "principales y cómo aparece en AWS Cloud Practitioner."
        ),
        activity=_generic_activity(chosen_format, node.title),
        question=AssessmentQuestion(
            id=f"{node.id}-check",
            prompt="¿Cuál es el objetivo principal de este bloque de estudio?",
            options=[
                f"Comprender {node.title}",
                "Memorizar credenciales y claves de una cuenta real",
                "Ignorar los prerrequisitos de la ruta",
            ],
            correct_option_index=0,
            explanation=(
                f"Este bloque está enfocado en {node.title}; las fuentes AWS "
                "adjuntas delimitan el contenido evaluable."
            ),
        ),
        source_refs=_source_refs(node.id),
    )


def _hydrate_draft(
    draft: LessonDraft,
    node: BlueprintNode,
    profile: LearnerProfile,
) -> Lesson:
    """Attach only canonical identity, format and locally allowlisted URLs."""
    fallback = _local_lesson(node, profile)
    return Lesson(
        node_id=node.id,
        title=node.title,
        format=_format_for(node, profile),
        content=draft.content,
        activity=draft.activity,
        question=draft.question or fallback.question,
        source_refs=_source_refs(node.id),
    )


async def build_lesson_response(
    request: LessonRequest,
    *,
    settings: Settings,
    allow_claude: ProviderAllowance = _deny_provider,
    allow_minimax: ProviderAllowance = _deny_provider,
    claude_planner: LessonPlanner = generate_claude_lesson,
    minimax_planner: LessonPlanner = generate_minimax_lesson,
) -> LessonResponse | None:
    """Return Claude, MiniMax, or a deterministic lesson for any known node."""
    node = _find_node(request.node_id)
    if node is None:
        return None
    refs = _source_refs(node.id)

    if settings.claude_configured and allow_claude():
        outcome = await claude_planner(settings, node, refs, request.profile)
        if outcome.value is not None:
            return LessonResponse(
                lesson=_hydrate_draft(outcome.value, node, request.profile),
                degraded=False,
                source=ProviderName.CLAUDE.value,
            )

    if settings.minimax_configured and allow_minimax():
        outcome = await minimax_planner(settings, node, refs, request.profile)
        if outcome.value is not None:
            return LessonResponse(
                lesson=_hydrate_draft(outcome.value, node, request.profile),
                degraded=False,
                source=ProviderName.MINIMAX.value,
            )

    return LessonResponse(
        lesson=_local_lesson(node, request.profile),
        degraded=True,
        source="local_catalog",
    )


def build_lesson(node_id: str) -> Lesson | None:
    """Compatibility helper for deterministic callers and existing fixtures."""
    node = _find_node(node_id)
    if node is None:
        return None
    return _local_lesson(node, load_demo_profile())
