"use client";

import { useCallback, useMemo } from "react";
import { useWebSocket } from "@/lib/websocket/hooks";
import { useChatStore } from "@/lib/store/chat-store";
import type { Artifact, CodeExecution } from "@/lib/store/chat-store";
import { MessageList } from "./message-list";
import { ChatInput } from "./chat-input";
import { ConnectionStatusBadge } from "./connection-status-badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { AlertCircle } from "lucide-react";
import { $api } from "@/lib/api/query-client";
import { useSessionFiles } from "@/hooks/use-files";
import { useEffect } from "react";
import type { components } from "@/types/api";

type ApiMessage = components["schemas"]["MessageResponse"];

function extractHistoricalData(messages: ApiMessage[]) {
  const executions: CodeExecution[] = [];
  const artifacts: Artifact[] = [];

  for (const msg of messages) {
    const exec = msg.code_execution;
    if (!exec) continue;

    executions.push({
      id: exec.id,
      code: exec.code,
      status: exec.status,
      stdout: exec.stdout ?? "",
      stderr: exec.stderr ?? "",
      error: exec.error_message ?? undefined,
      execution_time_ms: exec.execution_time_ms ?? undefined,
      messageId: msg.id,
    });

    for (const art of exec.artifacts ?? []) {
      artifacts.push({
        id: art.id,
        type: art.artifact_type,
        title: art.filename,
        contentUrl: art.blob_url,
        filename: art.filename,
        fileSize: art.file_size,
        messageId: msg.id,
        executionId: exec.id,
      });
    }
  }

  return { executions, artifacts };
}

interface ChatContainerProps {
  sessionId: string;
}

export function ChatContainer({ sessionId }: ChatContainerProps) {
  const {
    messages,
    streamingMessage,
    isStreaming,
    isConnected,
    isConnecting,
    error,
    setMessages,
    setCodeExecutions,
    setArtifacts,
  } = useChatStore();

  const { sendMessage, retryExecution } = useWebSocket(sessionId);

  const { data: messageHistory } = $api.useQuery("get", "/api/sessions/{session_id}/messages", {
    params: {
      path: { session_id: sessionId },
    },
  });

  const { data: availableFiles } = useSessionFiles(sessionId);

  const historical = useMemo(
    () => (messageHistory ? extractHistoricalData(messageHistory) : null),
    [messageHistory]
  );

  useEffect(() => {
    if (messageHistory && historical) {
      setMessages(messageHistory);
      setCodeExecutions(historical.executions);
      setArtifacts(historical.artifacts);
    }
  }, [messageHistory, historical, setMessages, setCodeExecutions, setArtifacts]);

  const handleSendMessage = useCallback(
    (content: string, fileIds: string[]) => {
      sendMessage(content, fileIds);
    },
    [sendMessage]
  );

  const handleRetryExecution = useCallback(
    (executionId: string) => {
      retryExecution(executionId);
    },
    [retryExecution]
  );

  return (
    <div className="flex flex-col h-full">
      <div className="border-b px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ConnectionStatusBadge isConnected={isConnected} isConnecting={isConnecting} />
        </div>
      </div>

      {error && (
        <div className="px-6 pt-4">
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </div>
      )}

      <MessageList
        messages={messages}
        streamingMessage={streamingMessage}
        isStreaming={isStreaming}
        onRetryExecution={handleRetryExecution}
      />

      <div className="border-t p-4">
        <div className="max-w-3xl mx-auto">
          <ChatInput
            sessionId={sessionId}
            availableFiles={availableFiles ?? []}
            onSend={handleSendMessage}
            disabled={!isConnected || isStreaming}
            placeholder={
              isStreaming
                ? "Waiting for response..."
                : isConnected
                  ? "Ask a question about your data... Use @ to mention files"
                  : "Connecting..."
            }
          />
        </div>
      </div>
    </div>
  );
}
