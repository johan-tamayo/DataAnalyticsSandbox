"use client";

import { useMemo } from "react";
import ReactMarkdown from "react-markdown";
import { Avatar } from "@/components/ui/avatar";
import { User, Bot } from "lucide-react";
import { CodeBlock } from "./code-block";
import { TypingIndicator } from "./typing-indicator";
import type { components } from "@/types/api";
import { format } from "date-fns";

type MessageResponse = components["schemas"]["MessageResponse"];

interface ChatMessageProps {
  message: MessageResponse;
  isStreaming?: boolean;
}

export function ChatMessage({ message, isStreaming = false }: ChatMessageProps) {
  const isUser = message.role === "user";
  const isAssistant = message.role === "assistant";

  const formattedTime = useMemo(() => {
    try {
      return format(new Date(message.created_at), "h:mm a");
    } catch {
      return "";
    }
  }, [message.created_at]);

  return (
    <div className={`flex gap-4 mb-6 ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && (
        <Avatar className="h-8 w-8 shrink-0 bg-primary/10 flex items-center justify-center">
          <Bot className="h-5 w-5 text-primary" />
        </Avatar>
      )}

      <div className={`flex flex-col ${isUser ? "items-end" : "items-start"} max-w-[80%]`}>
        <div className="flex items-center gap-2 mb-1">
          <span className="text-sm font-medium">
            {isUser ? "You" : isAssistant ? "Assistant" : "System"}
          </span>
          {formattedTime && (
            <span className="text-xs text-muted-foreground" suppressHydrationWarning>
              {formattedTime}
            </span>
          )}
        </div>

        <div
          className={`rounded-lg px-4 py-3 ${
            isUser
              ? "bg-primary text-primary-foreground"
              : "bg-muted/50 text-foreground border border-border"
          }`}
        >
          {isUser ? (
            <div className="whitespace-pre-wrap">{message.content}</div>
          ) : (
            <div className="prose prose-sm dark:prose-invert max-w-none">
              {isStreaming && !message.content ? (
                <TypingIndicator />
              ) : (
                <>
                  <ReactMarkdown
                    components={{
                      code({ className, children, ...props }) {
                        const match = /language-(\w+)/.exec(className || "");
                        const codeString = String(children).replace(/\n$/, "");

                        if (match) {
                          return <CodeBlock language={match[1]} code={codeString} />;
                        }

                        return (
                          <code className="bg-zinc-800 px-1.5 py-0.5 rounded text-sm" {...props}>
                            {children}
                          </code>
                        );
                      },
                      p({ children }) {
                        return <p className="mb-2 last:mb-0">{children}</p>;
                      },
                      ul({ children }) {
                        return <ul className="list-disc list-inside mb-2">{children}</ul>;
                      },
                      ol({ children }) {
                        return <ol className="list-decimal list-inside mb-2">{children}</ol>;
                      },
                    }}
                  >
                    {message.content}
                  </ReactMarkdown>
                  {isStreaming && (
                    <span className="inline-block w-2 h-4 ml-1 bg-primary animate-pulse" />
                  )}
                </>
              )}
            </div>
          )}
        </div>
      </div>

      {isUser && (
        <Avatar className="h-8 w-8 shrink-0 bg-primary flex items-center justify-center">
          <User className="h-5 w-5 text-primary-foreground" />
        </Avatar>
      )}
    </div>
  );
}
