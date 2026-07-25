import { ArrowRight, RotateCcw, ShieldCheck, Sparkles } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { cloudpathApi } from "../api/cloudpath";
import type {
  AdaptRequest,
  AdaptResponse,
  Attempt,
  RouteState,
  SourceRef,
} from "../contracts/generated/contracts";
import { applyAdaptation } from "../features/route/applyAdaptation";
import { createFallbackDecision } from "../features/route/createFallbackDecision";
import { useSession } from "../state/SessionProvider";
import type { LocalSignal } from "../state/sessionTypes";
import "./recalibrated.css";

type AdaptationResult = AdaptResponse & {
  failedOnline?: boolean;
};

const pendingAdaptations = new Map<string, Promise<AdaptationResult>>();

function adaptationKey(route: RouteState, attempt: Attempt): string {
  return `${route.routeVersion}:${attempt.nodeId}:${attempt.createdAt}`;
}

function requestAdaptation(
  profile: NonNullable<ReturnType<typeof useSession>["state"]["profile"]>,
  route: RouteState,
  attempt: Attempt,
  localSignal: LocalSignal | null,
): Promise<AdaptationResult> {
  const key = adaptationKey(route, attempt);
  const existing = pendingAdaptations.get(key);
  if (existing) {
    return existing;
  }

  const request = cloudpathApi
    .adapt({
      profile,
      routeVersion: route.routeVersion,
      nodeIds: route.nodes.map((node) => node.id) as AdaptRequest["nodeIds"],
      attempts: [attempt],
    })
    .then((response) => response as AdaptationResult)
    .catch(
      (): AdaptationResult => ({
        decision: createFallbackDecision(
          route.routeVersion,
          localSignal ?? undefined,
        ),
        degraded: true,
        source: "deterministic",
        failedOnline: true,
      }),
    );

  pendingAdaptations.set(key, request);
  return request;
}

function uniqueSources(sources: SourceRef[]): SourceRef[] {
  return sources.filter(
    (source, index, all) =>
      all.findIndex((candidate) => candidate.url === source.url) === index,
  );
}

export default function RecalibratedPage() {
  const { state, dispatch } = useSession();
  const navigate = useNavigate();
  const statusRef = useRef<HTMLDivElement>(null);
  const [phase, setPhase] = useState<"loading" | "ready" | "error">(
    state.lastAdaptation ? "ready" : "loading",
  );
  const [message, setMessage] = useState("");
  const latestAttempt = state.attempts.at(-1) ?? null;

  useEffect(() => {
    if (
      !state.profile ||
      !state.route ||
      !latestAttempt ||
      state.lastAdaptation
    ) {
      return;
    }

    let current = true;
    const routeBefore = state.route;
    const startedAt = performance.now();

    void requestAdaptation(
      state.profile,
      routeBefore,
      latestAttempt,
      state.localSignal,
    ).then(
      (response) => {
        if (!current) {
          return;
        }

        const routeAfter = applyAdaptation(routeBefore, response.decision);
        if (routeAfter === routeBefore) {
          setPhase("error");
          setMessage(
            "La ruta cambió mientras analizábamos tu respuesta. Conservamos la versión vigente.",
          );
          return;
        }

        const finish = () => {
          if (!current) {
            return;
          }
          dispatch({
            type: "adaptation/applied",
            payload: {
              decision: response.decision,
              routeBefore,
              routeAfter,
              source: response.source,
              degraded: response.degraded,
            },
          });
          setMessage(
            response.failedOnline
              ? "Estás sin conexión. Tu ruta en modo respaldo sigue disponible para practicar."
              : response.degraded
                ? "Aplicamos la adaptación local verificada."
                : "El diagnóstico personalizado ya está aplicado.",
          );
          setPhase("ready");
          window.requestAnimationFrame(() => statusRef.current?.focus());
        };

        const remaining = Math.max(0, 520 - (performance.now() - startedAt));
        window.setTimeout(finish, remaining);
      },
    );

    return () => {
      current = false;
    };
  }, [
    dispatch,
    latestAttempt,
    state.lastAdaptation,
    state.localSignal,
    state.profile,
    state.route,
  ]);

  const applied = state.lastAdaptation;
  const insertedNode = useMemo(
    () =>
      applied?.decision.operations.find(
        (operation) => operation.type === "insert_node",
      ),
    [applied],
  );
  const sources = useMemo(
    () =>
      uniqueSources([
        ...(applied?.decision.sourceRefs ?? []),
        ...(insertedNode?.type === "insert_node"
          ? (insertedNode.node.sourceRefs ?? [])
          : []),
      ]),
    [applied, insertedNode],
  );

  if (!state.profile || !state.route || !latestAttempt) {
    return <Navigate replace to="/route" />;
  }

  const isJudgedMisconception =
    latestAttempt.nodeId === "security-iam-fundamentals" &&
    !latestAttempt.correct &&
    latestAttempt.confidence === "high";
  const adjustedNode = applied?.routeAfter.nodes.find(
    (node) => node.id === latestAttempt.nodeId,
  );

  const keepPreviousRoute = () => {
    if (!applied) {
      return;
    }
    dispatch({ type: "route/replaced", payload: applied.routeBefore });
    navigate("/route");
  };

  return (
    <section className="recalibrated-page" aria-labelledby="recalibrated-title">
      <header className="recalibrated-heading">
        <span className="eyebrow">
          <Sparkles size={14} aria-hidden="true" />
          Señal detectada ·{" "}
          {latestAttempt.confidence === "high"
            ? "confianza alta"
            : "confianza baja"}
        </span>
        <h1 id="recalibrated-title">
          {isJudgedMisconception
            ? "No fallaste la ruta."
            : latestAttempt.correct
              ? "Confirmaste el concepto."
              : "Detectamos una duda útil."}
          <span>
            {isJudgedMisconception
              ? " La ruta aprendió de ti."
              : " El camino cambió contigo."}
          </span>
        </h1>
        <p>
          {isJudgedMisconception
            ? "Confundiste control de acceso con cifrado. Insertamos una comparación corta entre IAM y KMS antes de que el concepto se convierta en una laguna."
            : latestAttempt.correct
              ? "Tu respuesta fue correcta. Actualizamos el dominio de este paso y conservamos la siguiente parte de la ruta."
              : "Tu nivel de confianza indicó que conviene reforzar este paso antes de continuar."}
        </p>
      </header>

      {state.localSignal ? (
        <div className="local-signal" aria-live="polite">
          <span>Señal provisional aplicada</span>
          <strong>{state.localSignal.masteryDelta} dominio</strong>
          <small>
            {state.localSignal.kind === "correct_mental_model"
              ? "Corrigiendo modelo mental"
              : "Ajustando el siguiente paso"}
          </small>
        </div>
      ) : null}

      <div
        className={`adaptation-status adaptation-status-${phase}`}
        ref={statusRef}
        role="status"
        tabIndex={phase === "ready" ? -1 : undefined}
      >
        {phase === "loading" ? (
          <>
            <span className="status-pulse" aria-hidden="true" />
            Recalculando el siguiente paso…
          </>
        ) : phase === "error" ? (
          message
        ) : (
          <>
            <ShieldCheck size={18} aria-hidden="true" />
            <strong>
              {applied?.degraded ? "Modo respaldo" : "Diagnóstico personalizado"}
            </strong>
            <span>{message}</span>
          </>
        )}
      </div>

      {applied ? (
        <>
          <div className="route-diff" aria-label="Comparación de la ruta">
            <article className="route-diff-card route-diff-before">
              <span>Antes</span>
              <strong>IAM fundamentals</strong>
              <small>
                Dominio {applied.routeBefore.nodes.find(
                  (node) => node.id === latestAttempt.nodeId,
                )?.mastery ?? 0}
                %
              </small>
            </article>
            <ArrowRight className="route-diff-arrow" aria-hidden="true" />
            <article
              className={`route-diff-card ${
                insertedNode ? "route-diff-inserted" : "route-diff-updated"
              }`}
            >
              <span>
                {insertedNode ? "Intervención insertada" : "Dominio actualizado"}
              </span>
              <strong>
                {insertedNode?.type === "insert_node"
                  ? insertedNode.node.title
                  : adjustedNode?.title}
              </strong>
              <small>
                {insertedNode?.type === "insert_node"
                  ? `${insertedNode.node.durationMinutes} min · ${insertedNode.node.format}`
                  : `${adjustedNode?.mastery ?? 0}% de dominio`}
              </small>
            </article>
          </div>

          <div className="recalibrated-actions">
            {insertedNode?.type === "insert_node" ? (
              <Link
                className="button button-primary"
                to={`/lesson/${insertedNode.node.id}`}
              >
                Iniciar práctica guiada
                <ArrowRight size={17} aria-hidden="true" />
              </Link>
            ) : (
              <Link className="button button-primary" to="/route">
                Volver a mi ruta
                <ArrowRight size={17} aria-hidden="true" />
              </Link>
            )}
            <button
              className="button button-quiet"
              type="button"
              onClick={keepPreviousRoute}
            >
              <RotateCcw size={16} aria-hidden="true" />
              Mantener mi ruta anterior
            </button>
          </div>

          {sources.length > 0 ? (
            <aside className="adaptation-sources" aria-label="Fuentes del ajuste">
              <p>Decisión respaldada por documentación oficial</p>
              <ul>
                {sources.map((source) => (
                  <li key={source.url}>
                    <a href={source.url} rel="noreferrer" target="_blank">
                      {source.title}
                    </a>
                    <span>{source.provider}</span>
                  </li>
                ))}
              </ul>
            </aside>
          ) : null}
        </>
      ) : null}
    </section>
  );
}
