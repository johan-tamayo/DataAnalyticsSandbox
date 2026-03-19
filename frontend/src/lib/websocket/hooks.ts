/**
 * React hooks for WebSocket integration.
 *
 * Encapsulates the full WebSocket lifecycle so consumers never
 * touch the raw ChatWebSocket instance.
 */
import { useCallback, useEffect, useRef } from "react";
import { ChatWebSocket } from "./client";
import { useChatStore, createLocalMessage } from "../store/chat-store";
import type { ServerMessage } from "@/types/websocket";

export function useWebSocket(sessionId: string) {
  const wsRef = useRef<ChatWebSocket | null>(null);

  const {
    setConnected,
    setConnecting,
    setError,
    addMessage,
    appendToStreamingMessage,
    completeStreamingMessage,
    startStreaming,
    addCodeExecution,
    updateExecutionStatus,
    addArtifact,
    clearArtifacts,
    clearCodeExecutions,
  } = useChatStore();

  const handleMessage = useCallback(
    (message: ServerMessage) => {
      switch (message.type) {
        case "connected":
          setConnected(true);
          setConnecting(false);
          break;

        case "assistant_message_start":
          startStreaming();
          break;

        case "assistant_message_delta":
          appendToStreamingMessage(message.delta);
          break;

        case "assistant_message_complete":
          completeStreamingMessage(message.message_id, message.content);
          break;

        case "code_generated":
          addCodeExecution({
            id: message.execution_id,
            code: message.code,
            status: "pending",
            stdout: "",
            stderr: "",
            messageId: message.message_id,
          });
          break;

        case "execution_status":
          updateExecutionStatus(message.execution_id, {
            status: message.status,
            stdout: message.stdout,
            stderr: message.stderr,
            error: message.error,
            executionTimeMs: message.execution_time_ms,
          });
          break;

        case "artifact_created":
          addArtifact({
            id: message.artifact.id,
            type: message.artifact.type,
            title: message.artifact.title,
            contentUrl: message.artifact.content_url,
            messageId: message.message_id,
            executionId: message.execution_id,
          });
          break;

        case "prompt_rejected":
          addMessage(createLocalMessage("assistant", message.reason, sessionId));
          break;

        case "error":
          setError(message.message);
          break;

        case "done":
        case "pong":
          break;

        default:
          console.warn("Unknown message type:", message);
      }
    },
    [
      sessionId,
      setConnected,
      setConnecting,
      setError,
      addMessage,
      appendToStreamingMessage,
      completeStreamingMessage,
      startStreaming,
      addCodeExecution,
      updateExecutionStatus,
      addArtifact,
    ]
  );

  // Connect on mount, disconnect on unmount / sessionId change.
  // handleMessage is included so the WS always uses the latest handler,
  // though in practice Zustand actions are stable references.
  useEffect(() => {
    clearArtifacts();
    clearCodeExecutions();
    setConnecting(true);

    const ws = new ChatWebSocket({
      sessionId,
      onMessage: handleMessage,
      onOpen: () => {
        setConnected(true);
        setConnecting(false);
        setError(null);
      },
      onClose: () => {
        setConnected(false);
      },
      onError: () => {
        setError("WebSocket connection failed");
        setConnecting(false);
      },
    });

    ws.connect();
    wsRef.current = ws;

    return () => {
      ws.disconnect();
      wsRef.current = null;
    };
  }, [
    sessionId,
    handleMessage,
    clearArtifacts,
    clearCodeExecutions,
    setConnecting,
    setConnected,
    setError,
  ]);

  const sendMessage = useCallback(
    (content: string, fileIds: string[] = []) => {
      const ws = wsRef.current;
      if (!ws || !content.trim()) return;

      addMessage(createLocalMessage("user", content, sessionId));

      ws.send({
        type: "user_message",
        content,
        file_ids: fileIds.length > 0 ? fileIds : undefined,
      });
    },
    [sessionId, addMessage]
  );

  const retryExecution = useCallback((executionId: string) => {
    const ws = wsRef.current;
    if (!ws) return;
    ws.send({
      type: "retry_execution",
      execution_id: executionId,
    });
  }, []);

  return { sendMessage, retryExecution };
}
