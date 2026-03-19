"use client";

import { useEffect, useRef, useCallback } from "react";
import { ChatMessage } from "./chat-message";
import { CodeOutput } from "@/components/execution";
import { ArtifactViewer } from "@/components/artifacts";
import { useChatStore } from "@/lib/store/chat-store";
import { useGroupedMessages } from "@/hooks/use-grouped-messages";
import type { components } from "@/types/api";

type MessageResponse = components["schemas"]["MessageResponse"];

interface MessageListProps {
  messages: MessageResponse[];
  streamingMessage?: string;
  isStreaming?: boolean;
  onRetryExecution?: (executionId: string) => void;
  readOnly?: boolean;
}

function getRetryHandler(
  executionId: string,
  status: string,
  onRetry?: (id: string) => void
): (() => void) | undefined {
  return status === "failed" && onRetry ? () => onRetry(executionId) : undefined;
}

export function MessageList({
  messages,
  streamingMessage,
  isStreaming,
  onRetryExecution,
  readOnly = false,
}: MessageListProps) {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const { codeExecutions, artifacts } = useChatStore();

  const {
    executionsByMessage,
    artifactsByMessage,
    unlinkedExecutions,
    unlinkedArtifacts,
    streamingMessageObj,
  } = useGroupedMessages(messages, codeExecutions, artifacts, streamingMessage, isStreaming);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingMessage, codeExecutions, artifacts, scrollToBottom]);

  return (
    <div ref={containerRef} className="flex-1 overflow-y-auto p-6">
      <div className="max-w-3xl mx-auto">
        {messages.length === 0 && !streamingMessageObj && (
          <div className="text-center py-12">
            <p className="text-muted-foreground">No messages yet. Start a conversation!</p>
          </div>
        )}

        {messages.map((message) => {
          const msgExecs = executionsByMessage.get(message.id) || [];
          const msgArtifacts = artifactsByMessage.get(message.id) || [];

          return (
            <div key={message.id}>
              <ChatMessage message={message} readOnly={readOnly} />

              {msgExecs.map((execution) => (
                <CodeOutput
                  key={execution.id}
                  execution={execution}
                  onRetry={getRetryHandler(execution.id, execution.status, onRetryExecution)}
                />
              ))}

              {msgArtifacts.map((artifact) => (
                <ArtifactViewer key={artifact.id} artifact={artifact} />
              ))}
            </div>
          );
        })}

        {streamingMessageObj && <ChatMessage message={streamingMessageObj} isStreaming={true} />}

        {unlinkedExecutions.map((execution) => (
          <CodeOutput
            key={execution.id}
            execution={execution}
            onRetry={getRetryHandler(execution.id, execution.status, onRetryExecution)}
          />
        ))}
        {unlinkedArtifacts.map((artifact) => (
          <ArtifactViewer key={artifact.id} artifact={artifact} />
        ))}

        <div ref={messagesEndRef} />
      </div>
    </div>
  );
}
