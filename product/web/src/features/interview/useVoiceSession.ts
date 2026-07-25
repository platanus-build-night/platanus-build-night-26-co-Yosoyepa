import {
  GoogleGenAI,
  Modality,
  type LiveServerMessage,
  type Session,
} from "@google/genai";
import { useCallback, useEffect, useRef, useState } from "react";

import {
  cloudpathApi,
  getAnonymousSessionId,
} from "../../api/cloudpath";
import {
  transition,
  type InterviewMachineState,
} from "./interviewMachine";
import {
  startMicrophoneCapture,
  type MicrophoneCapture,
} from "./audio/capture";
import { PcmPlayback } from "./audio/playback";

interface VoiceSessionOptions {
  onTranscript: (transcript: string) => void;
  onFallback: (reason: string) => void;
}

export interface VoiceSessionController {
  state: InterviewMachineState;
  transcript: string;
  start: () => Promise<void>;
  finish: () => Promise<void>;
  stop: () => Promise<void>;
}

function appendLine(current: string, speaker: "Tú" | "Mentor", text: string) {
  const clean = text.trim();
  if (!clean) {
    return current;
  }
  return `${current}${current ? "\n" : ""}${speaker}: ${clean}`;
}

export function useVoiceSession({
  onTranscript,
  onFallback,
}: VoiceSessionOptions): VoiceSessionController {
  const [state, setState] = useState<InterviewMachineState>({
    status: "idle",
  });
  const [transcript, setTranscript] = useState("");
  const sessionRef = useRef<Session | null>(null);
  const captureRef = useRef<MicrophoneCapture | null>(null);
  const playbackRef = useRef(new PcmPlayback());
  const attemptedRef = useRef(false);
  const stoppingRef = useRef(false);

  const updateTranscript = useCallback(
    (speaker: "Tú" | "Mentor", text: string) => {
      setTranscript((current) => {
        const next = appendLine(current, speaker, text);
        onTranscript(next);
        return next;
      });
    },
    [onTranscript],
  );

  const stop = useCallback(async () => {
    stoppingRef.current = true;
    const capture = captureRef.current;
    captureRef.current = null;
    if (capture) {
      await capture.stop();
    }
    const session = sessionRef.current;
    sessionRef.current = null;
    session?.close();
    await playbackRef.current.close();
  }, []);

  const degrade = useCallback(
    async (reason: string) => {
      await stop();
      setState((current) =>
        transition(current, { type: "SOCKET_DROPPED", reason }),
      );
      onFallback(reason);
    },
    [onFallback, stop],
  );

  const onMessage = useCallback(
    (message: LiveServerMessage) => {
      const content = message.serverContent;
      const userText = content?.inputTranscription?.text;
      const mentorText = content?.outputTranscription?.text;
      if (userText) {
        updateTranscript("Tú", userText);
      }
      if (mentorText) {
        updateTranscript("Mentor", mentorText);
      }
      if (content?.interrupted) {
        playbackRef.current.clear();
      }
      if (message.data) {
        setState((current) =>
          transition(current, { type: "MODEL_SPEAKING" }),
        );
        void playbackRef.current.enqueue(message.data);
      }
      if (content?.turnComplete) {
        setState((current) => transition(current, { type: "MODEL_DONE" }));
      }
    },
    [updateTranscript],
  );

  const start = useCallback(async () => {
    if (attemptedRef.current) {
      onFallback("La sesión de voz ya se utilizó; continuamos por escrito.");
      setState({ status: "text", reason: "voice_already_used" });
      return;
    }
    attemptedRef.current = true;
    stoppingRef.current = false;
    setState((current) => transition(current, { type: "CONSENT" }));
    try {
      const token = await cloudpathApi.voiceToken(getAnonymousSessionId());
      if (token.degraded) {
        setState((current) =>
          transition(current, {
            type: "DEGRADED",
            reason: "La voz no está disponible. Conservamos el modo escrito.",
          }),
        );
        onFallback("La voz no está disponible. Conservamos el modo escrito.");
        return;
      }
      setState((current) => transition(current, { type: "TOKEN_READY" }));
      const ai = new GoogleGenAI({
        apiKey: token.token,
        httpOptions: { apiVersion: "v1beta" },
      });
      const session = await ai.live.connect({
        model: token.model,
        config: { responseModalities: [Modality.AUDIO] },
        callbacks: {
          onopen: () => {
            setState((current) =>
              transition(current, { type: "CONNECTED" }),
            );
          },
          onmessage: onMessage,
          onerror: () => {
            if (!stoppingRef.current) {
              void degrade(
                "La conexión de voz se interrumpió. Tus respuestas se conservan.",
              );
            }
          },
          onclose: () => {
            if (!stoppingRef.current) {
              void degrade(
                "La sesión de voz terminó. Puedes continuar por escrito.",
              );
            }
          },
        },
      });
      sessionRef.current = session;
      captureRef.current = await startMicrophoneCapture((data) => {
        session.sendRealtimeInput({
          audio: { data, mimeType: "audio/pcm;rate=16000" },
        });
      });
      setState((current) => transition(current, { type: "CONNECTED" }));
    } catch (error) {
      const permissionDenied =
        error instanceof DOMException &&
        (error.name === "NotAllowedError" ||
          error.name === "PermissionDeniedError");
      await degrade(
        permissionDenied
          ? "No activamos el micrófono. Puedes responder por escrito."
          : "La voz no pudo iniciar. Puedes responder por escrito.",
      );
    }
  }, [degrade, onFallback, onMessage]);

  const finish = useCallback(async () => {
    sessionRef.current?.sendRealtimeInput({ audioStreamEnd: true });
    await stop();
  }, [stop]);

  useEffect(
    () => () => {
      void stop();
    },
    [stop],
  );

  return { state, transcript, start, finish, stop };
}
