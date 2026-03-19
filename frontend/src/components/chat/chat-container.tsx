"use client";

import { useEffect, useRef } from "react";
import { useWebSocket } from "@/lib/websocket/hooks";
import { useChatStore } from "@/lib/store/chat-store";
import { MessageList } from "./message-list";
import { ChatInput } from "./chat-input";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { AlertCircle, Wifi, WifiOff } from "lucide-react";
import { $api } from "@/lib/api/query-client";
import { useSessionFiles } from "@/hooks/use-files";
import type { ChatWebSocket } from "@/lib/websocket/client";

interface ChatContainerProps {
  sessionId: string;
}

export function ChatContainer({ sessionId }: ChatContainerProps) {
  const wsRef = useRef<ChatWebSocket | null>(null);

  const { messages, streamingMessage, isStreaming, isConnected, isConnecting, error, setMessages } =
    useChatStore();

  const { connect, sendMessage } = useWebSocket(sessionId);

  // Load message history from API
  const { data: messageHistory } = $api.useQuery("get", "/api/sessions/{session_id}/messages", {
    params: {
      path: { session_id: sessionId },
    },
  });

  const { data: availableFiles } = useSessionFiles(sessionId);

  // Initialize: Load history (only once when data arrives)
  useEffect(() => {
    if (messageHistory) {
      setMessages(messageHistory);
    }
  }, [messageHistory, setMessages]);

  // Connect WebSocket
  useEffect(() => {
    wsRef.current = connect();

    return () => {
      wsRef.current?.disconnect();
    };
  }, [sessionId, connect]);

  const handleSendMessage = (content: string, fileIds: string[]) => {
    sendMessage(wsRef.current, content, fileIds);
  };

  return (
    <div className="flex flex-col h-full">
      {/* Connection status */}
      <div className="border-b px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          {isConnecting && (
            <Badge variant="secondary" className="gap-1">
              <WifiOff className="h-3 w-3" />
              Connecting...
            </Badge>
          )}
          {isConnected && (
            <Badge variant="default" className="gap-1 bg-green-600">
              <Wifi className="h-3 w-3" />
              Connected
            </Badge>
          )}
          {!isConnected && !isConnecting && (
            <Badge variant="destructive" className="gap-1">
              <WifiOff className="h-3 w-3" />
              Disconnected
            </Badge>
          )}
        </div>
      </div>

      {/* Error display */}
      {error && (
        <div className="px-6 pt-4">
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </div>
      )}

      {/* Message list */}
      <MessageList
        messages={messages}
        streamingMessage={streamingMessage}
        isStreaming={isStreaming}
      />

      {/* Input area */}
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
