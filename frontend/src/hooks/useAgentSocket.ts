import { useCallback, useEffect, useRef } from "react";
import { AgentWebSocketClient } from "@/services/websocket";
import { useSessionStore } from "@/stores/session.store";

// Shared singleton client per browser tab to avoid duplicate sockets across routes
const sharedClient = new AgentWebSocketClient();
let listenersBound = false;

export function useAgentSocket() {
  const handleServerEvent = useSessionStore((s) => s.handleServerEvent);
  const setConnectionState = useSessionStore((s) => s.setConnectionState);
  const markConfirmationSubmitted = useSessionStore((s) => s.markConfirmationSubmitted);
  const markClarificationSubmitted = useSessionStore((s) => s.markClarificationSubmitted);
  const headlessRef = useRef<boolean>(false);

  useEffect(() => {
    if (listenersBound) return;
    listenersBound = true;
    sharedClient.onStateChange((st) => setConnectionState(st));
    sharedClient.onEvent((evt) => handleServerEvent(evt, headlessRef.current));
  }, [handleServerEvent, setConnectionState]);

  const startTask = useCallback(
    async (params: { task: string; provider?: string; model?: string; headless?: boolean }) => {
      headlessRef.current = Boolean(params.headless);
      sharedClient.disconnect();
      await sharedClient.connect();
      const sent = sharedClient.send({
        type: "start",
        request_id: `req_${Date.now()}`,
        task: params.task,
        provider: params.provider,
        model: params.model,
        headless: params.headless,
      });
      if (!sent) {
        throw new Error("WebSocket is not open.");
      }
    },
    []
  );

  const sendConfirmation = useCallback(
    (sessionId: string, interactionId: string, approved: boolean) => {
      markConfirmationSubmitted(sessionId);
      return sharedClient.send({
        type: "confirm_response",
        session_id: sessionId,
        interaction_id: interactionId,
        approved,
      });
    },
    [markConfirmationSubmitted]
  );

  const sendUserReply = useCallback(
    (sessionId: string, interactionId: string, answer: string) => {
      markClarificationSubmitted(sessionId);
      return sharedClient.send({
        type: "user_reply",
        session_id: sessionId,
        interaction_id: interactionId,
        answer,
      });
    },
    [markClarificationSubmitted]
  );

  const cancelSession = useCallback((sessionId: string) => {
    return sharedClient.send({ type: "cancel", session_id: sessionId });
  }, []);

  return {
    startTask,
    sendConfirmation,
    sendUserReply,
    cancelSession,
  };
}
