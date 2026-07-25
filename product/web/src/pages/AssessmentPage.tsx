import { useState } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";

import type { Attempt } from "../contracts/generated/contracts";
import {
  AssessmentForm,
  type AssessmentSubmission,
} from "../features/assessment/AssessmentForm";
import "../features/assessment/assessment.css";
import {
  evaluateAttempt,
  toLocalSignal,
} from "../features/assessment/evaluateAttempt";
import { getFallbackLesson } from "../features/lesson/lessonFallback";
import { useSession } from "../state/SessionProvider";

export default function AssessmentPage() {
  const { nodeId = "" } = useParams();
  const navigate = useNavigate();
  const { state, dispatch } = useSession();
  const [startedAt] = useState(() => performance.now());
  const lesson =
    state.activeLesson?.nodeId === nodeId
      ? state.activeLesson
      : getFallbackLesson(nodeId);

  if (!state.profile) {
    return <Navigate replace to="/interview" />;
  }

  if (!lesson) {
    return <Navigate replace to={`/lesson/${nodeId}`} />;
  }

  function submitAssessment({
    optionIndex,
    confidence,
  }: AssessmentSubmission) {
    if (!lesson) {
      return;
    }
    const correct = optionIndex === lesson.question.correctOptionIndex;
    const evaluation = evaluateAttempt(correct, confidence);
    const attempt: Attempt = {
      nodeId: lesson.nodeId,
      answer: lesson.question.options[optionIndex] ?? "",
      correct,
      confidence,
      responseTimeMs: Math.min(
        600_000,
        Math.max(0, Math.round(performance.now() - startedAt)),
      ),
      hintsUsed: 0,
      createdAt: new Date().toISOString(),
    };

    dispatch({ type: "attempt/recorded", payload: attempt });
    dispatch({
      type: "route/local-signal",
      payload: toLocalSignal(lesson.nodeId, evaluation),
    });
    navigate("/route/recalibrated");
  }

  return (
    <section className="assessment-page">
      <header className="assessment-header">
        <div>
          <p className="assessment-kicker">Señal de dominio · 01</p>
          <h1>Decide como si fuera el examen.</h1>
          <p className="assessment-node">{lesson.title}</p>
        </div>
        <div className="assessment-progress" aria-label="Progreso: 72 por ciento">
          Ruta actual · 72%
          <span aria-hidden="true">
            <i />
          </span>
        </div>
      </header>
      <AssessmentForm
        question={lesson.question}
        onSubmit={submitAssessment}
      />
    </section>
  );
}
