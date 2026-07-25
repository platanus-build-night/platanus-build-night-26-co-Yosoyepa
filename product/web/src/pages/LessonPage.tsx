import { useEffect, useState } from "react";
import { Navigate, useParams } from "react-router-dom";

import { cloudpathApi } from "../api/cloudpath";
import type { Lesson } from "../contracts/generated/contracts";
import { getFallbackLesson } from "../features/lesson/lessonFallback";
import { LessonView } from "../features/lesson/LessonView";
import "../features/lesson/lesson.css";
import { useSession } from "../state/SessionProvider";

export default function LessonPage() {
  const { nodeId = "" } = useParams();
  const { state, dispatch } = useSession();
  const [lesson, setLesson] = useState<Lesson | null>(() =>
    state.activeLesson?.nodeId === nodeId ? state.activeLesson : null,
  );
  const [degraded, setDegraded] = useState(false);
  const [warning, setWarning] = useState<string>();
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!state.profile || !nodeId || lesson?.nodeId === nodeId) {
      return;
    }

    let active = true;
    const warningTimer = window.setTimeout(() => {
      if (active) {
        setWarning(
          "La fuente está tardando. Prepararemos la copia local verificada si hace falta.",
        );
      }
    }, 4_000);

    void cloudpathApi
      .lesson({ profile: state.profile, nodeId })
      .then((response) => {
        if (!active) {
          return;
        }
        setLesson(response.lesson);
        setDegraded(response.degraded);
        setWarning(
          response.degraded
            ? "Modo respaldo: estás viendo una copia local verificada."
            : undefined,
        );
        dispatch({ type: "lesson/loaded", payload: response.lesson });
        if (response.degraded) {
          dispatch({ type: "provider/degraded" });
        }
      })
      .catch(() => {
        if (!active) {
          return;
        }
        const fallback = getFallbackLesson(nodeId);
        if (!fallback) {
          setFailed(true);
          return;
        }
        setLesson(fallback);
        setDegraded(true);
        setWarning("Modo respaldo: estás viendo una copia local verificada.");
        dispatch({ type: "lesson/loaded", payload: fallback });
        dispatch({ type: "provider/degraded" });
      })
      .finally(() => window.clearTimeout(warningTimer));

    return () => {
      active = false;
      window.clearTimeout(warningTimer);
    };
  }, [dispatch, lesson?.nodeId, nodeId, state.profile]);

  if (!state.profile) {
    return <Navigate replace to="/interview" />;
  }

  if (failed) {
    return (
      <section className="lesson-page lesson-error">
        <h1>Esta microlección aún no está disponible.</h1>
        <a className="button button-secondary" href="/route">
          Volver a mi ruta
        </a>
      </section>
    );
  }

  if (!lesson) {
    return (
      <section className="lesson-page lesson-loading" role="status">
        <p>{warning ?? "Consultando la microlección y sus fuentes…"}</p>
      </section>
    );
  }

  return (
    <section className="lesson-page">
      {warning ? (
        <p className="provider-message" role="status">
          {warning}
        </p>
      ) : null}
      <LessonView lesson={lesson} degraded={degraded} />
    </section>
  );
}
