"use client";

import { useEffect, useRef } from "react";
import { ChatMessage } from "./chat-message";
import { CodeOutput } from "@/components/execution";
import { ArtifactViewer } from "@/components/artifacts";
import { useChatStore } from "@/lib/store/chat-store";
import type { components } from "@/types/api";

type MessageResponse = components["schemas"]["MessageResponse"];

interface MessageListProps {
  messages: MessageResponse[];
  streamingMessage?: string;
  isStreaming?: boolean;
}

export function MessageList({ messages, streamingMessage, isStreaming }: MessageListProps) {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const { codeExecutions, artifacts } = useChatStore();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingMessage, codeExecutions, artifacts]);

  // Create a temporary streaming message for display
  const streamingMessageObj: MessageResponse | null =
    isStreaming && streamingMessage
      ? {
          role: "assistant",
          content: streamingMessage,
          id: "streaming",
          session_id: messages[0]?.session_id || "",
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        }
      : null;

  return (
    <div ref={containerRef} className="flex-1 overflow-y-auto p-6">
      <div className="max-w-3xl mx-auto">
        {messages.length === 0 && !streamingMessageObj && (
          <div className="text-center py-12">
            <p className="text-muted-foreground">No messages yet. Start a conversation!</p>
          </div>
        )}

        {messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}

        {streamingMessageObj && <ChatMessage message={streamingMessageObj} isStreaming={true} />}

        {/* Display code executions */}
        {codeExecutions.map((execution) => (
          <CodeOutput key={execution.id} execution={execution} />
        ))}

        {/* Display artifacts */}
        {artifacts.map((artifact) => (
          <ArtifactViewer key={artifact.id} artifact={artifact} />
        ))}

        <div ref={messagesEndRef} />
      </div>
    </div>
  );
}
