"use client";

import { useMemo, type ReactNode } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import { Avatar } from "@/components/ui/avatar";
import { User, Bot, FileText } from "lucide-react";
import { CodeBlock } from "./code-block";
import { TypingIndicator } from "./typing-indicator";
import { ShareButton } from "./share-button";
import type { components } from "@/types/api";
import { format } from "date-fns";

type MessageResponse = components["schemas"]["MessageResponse"];

const MENTION_RE = /@\[([^\]]+)\]\([^)]+\)/g;

function renderMentions(text: string): ReactNode[] {
  const parts: ReactNode[] = [];
  let lastIndex = 0;

  for (const match of text.matchAll(MENTION_RE)) {
    if (match.index! > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    parts.push(
      <span
        key={match.index}
        className="inline-flex items-center gap-1 rounded bg-primary-foreground/20 px-1.5 py-0.5 text-sm font-medium"
      >
        <FileText className="h-3 w-3 shrink-0" />@{match[1]}
      </span>
    );
    lastIndex = match.index! + match[0].length;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }

  return parts;
}

const markdownComponents: Components = {
  code({ className, children, ...props }) {
    const match = /language-(\w+)/.exec(className || "");
    const codeString = String(children).replace(/\n$/, "");

    if (match) {
      return <CodeBlock language={match[1]} code={codeString} />;
    }

    return (
      <code className="bg-muted px-1.5 py-0.5 rounded text-sm" {...props}>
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
};

interface ChatMessageProps {
  message: MessageResponse;
  isStreaming?: boolean;
  readOnly?: boolean;
}

export function ChatMessage({ message, isStreaming = false, readOnly = false }: ChatMessageProps) {
  const isUser = message.role === "user";

  const formattedTime = useMemo(() => {
    try {
      return format(new Date(message.created_at), "h:mm a");
    } catch {
      return "";
    }
  }, [message.created_at]);

  return (
    <div className={`group flex gap-4 mb-6 ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && (
        <Avatar className="h-8 w-8 shrink-0 bg-primary/10 flex items-center justify-center">
          <Bot className="h-5 w-5 text-primary" />
        </Avatar>
      )}

      <div className={`flex flex-col ${isUser ? "items-end" : "items-start"} max-w-[80%]`}>
        <div className="flex items-center gap-2 mb-1">
          <span className="text-sm font-medium">{isUser ? "You" : "Assistant"}</span>
          {formattedTime && (
            <span className="text-xs text-muted-foreground" suppressHydrationWarning>
              {formattedTime}
            </span>
          )}
          {!isUser && !isStreaming && !readOnly && (
            <ShareButton sessionId={message.session_id} messageId={message.id} />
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
            <div className="whitespace-pre-wrap">{renderMentions(message.content)}</div>
          ) : (
            <div className="prose prose-sm dark:prose-invert max-w-none">
              {isStreaming && !message.content ? (
                <TypingIndicator />
              ) : (
                <>
                  <ReactMarkdown components={markdownComponents}>{message.content}</ReactMarkdown>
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
