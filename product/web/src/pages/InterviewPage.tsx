import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { cloudpathApi } from "../api/cloudpath";
import { interviewQuestions } from "../content/interviewQuestions";
import type {
  InterviewAnswer,
  ProfileRequest,
} from "../contracts/generated/contracts";
import { InterviewPanel } from "../features/interview/InterviewPanel";
import "../features/interview/interview.css";
import { useVoiceSession } from "../features/interview/useVoiceSession";
import { useSession } from "../state/SessionProvider";

export default function InterviewPage() {
  const navigate = useNavigate();
  const { dispatch } = useSession();
  const [forceText, setForceText] = useState(false);
  const [reason, setReason] = useState<string>();
  const [step, setStep] = useState(0);
  const [answer, setAnswer] = useState("");
  const [answers, setAnswers] = useState<InterviewAnswer[]>([]);
  const [validationError, setValidationError] = useState<string>();
  const [submitting, setSubmitting] = useState(false);

  const voice = useVoiceSession({
    onTranscript: (transcript) =>
      dispatch({ type: "interview/transcript", payload: transcript }),
    onFallback: (message) => {
      setForceText(true);
      setReason(message);
    },
  });

  async function createProfile(
    finalAnswers: InterviewAnswer[],
    transcript: string,
  ) {
    setSubmitting(true);
    setReason("Estamos convirtiendo tus señales en una ruta.");
    const warning = window.setTimeout(
      () =>
        setReason(
          "La personalización está tardando más de lo usual. El modo respaldo sigue disponible.",
        ),
      8_000,
    );
    try {
      const response = await cloudpathApi.profile({
        transcript,
        answers: finalAnswers as NonNullable<ProfileRequest["answers"]>,
      });
      dispatch({ type: "profile/loaded", payload: response });
      dispatch({ type: "interview/transcript", payload: "" });
      navigate("/route");
    } catch {
      setSubmitting(false);
      setForceText(true);
      setReason(
        "No pudimos crear el perfil todavía. Tus respuestas se conservan para intentarlo de nuevo.",
      );
    } finally {
      window.clearTimeout(warning);
    }
  }

  function submitWrittenAnswer() {
    const clean = answer.trim();
    if (!clean) {
      setValidationError(
        "Aún no has escrito una respuesta. Cuéntanos tu idea para registrar esta señal.",
      );
      return;
    }
    const currentQuestion = interviewQuestions[step];
    if (!currentQuestion) {
      return;
    }
    const nextAnswer = {
      questionId: currentQuestion.id,
      answer: clean,
    };
    const nextAnswers = [...answers, nextAnswer];
    setAnswers(nextAnswers);
    dispatch({ type: "interview/answered", payload: nextAnswer });
    setAnswer("");
    setValidationError(undefined);
    if (step + 1 === interviewQuestions.length) {
      void createProfile(nextAnswers, voice.transcript);
      return;
    }
    setStep((current) => current + 1);
  }

  async function finishVoice() {
    await voice.finish();
    await createProfile(answers, voice.transcript);
  }

  async function useWrittenMode() {
    await voice.stop();
    setForceText(true);
    setReason(
      voice.transcript
        ? "La conversación se conserva como contexto. Continúa por escrito."
        : "Modo escrito activo. Responde a tu ritmo.",
    );
  }

  const status = submitting
    ? "submitting"
    : forceText
      ? "text"
      : voice.state.status;

  return (
    <div className="interview-page">
      <InterviewPanel
        status={status}
        reason={reason ?? voice.state.reason}
        question={interviewQuestions[step]}
        step={step}
        total={interviewQuestions.length}
        answer={answer}
        transcript={voice.transcript}
        validationError={validationError}
        onAnswer={setAnswer}
        onConsent={() => void voice.start()}
        onUseText={() => void useWrittenMode()}
        onWrittenSubmit={submitWrittenAnswer}
        onFinishVoice={() => void finishVoice()}
      />
    </div>
  );
}
