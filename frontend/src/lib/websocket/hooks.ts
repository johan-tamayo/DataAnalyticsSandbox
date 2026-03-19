/**
 * React hooks for WebSocket integration
 */
import { useCallback } from "react";
import { ChatWebSocket } from "./client";
import { useChatStore } from "../store/chat-store";
import type { ServerMessage } from "@/types/websocket";

export function useWebSocket(sessionId: string) {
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
          });
          break;

        case "execution_status":
          updateExecutionStatus(
            message.execution_id,
            message.status,
            message.stdout,
            message.stderr,
            message.error,
            message.execution_time_ms
          );
          break;

        case "artifact_created":
          addArtifact(message.artifact);
          break;

        case "error":
          setError(message.message);
          break;

        case "done":
          // Streaming complete
          break;

        case "pong":
          // Pong response to ping - connection is alive
          break;

        default:
          console.warn("Unknown message type:", message);
      }
    },
    [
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

  const connect = useCallback(() => {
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
    return ws;
  }, [sessionId, handleMessage, setConnected, setConnecting, setError]);

  const sendMessage = useCallback(
    (ws: ChatWebSocket | null, content: string, fileIds: string[] = []) => {
      if (!ws || !content.trim()) {
        return;
      }

      // Add user message to store immediately
      addMessage({
        role: "user",
        content,
        id: crypto.randomUUID(),
        session_id: sessionId,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      });

      // Send to server with file context
      ws.send({
        type: "user_message",
        content,
        file_ids: fileIds.length > 0 ? fileIds : undefined,
      });
    },
    [sessionId, addMessage]
  );

  return {
    connect,
    sendMessage,
  };
}
