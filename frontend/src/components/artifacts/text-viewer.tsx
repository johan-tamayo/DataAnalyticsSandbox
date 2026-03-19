"use client";

import { useMemo } from "react";
import { cn } from "@/lib/utils";
import { Skeleton } from "@/components/ui/skeleton";
import { CodeBlock } from "@/components/chat/code-block";
import { AlertCircle } from "lucide-react";
import { useRemoteText } from "@/hooks/use-remote-text";

interface TextViewerProps {
  type: string;
  contentUrl: string;
  className?: string;
  maxHeight?: string;
}

export function TextViewer({ type, contentUrl, className, maxHeight = "400px" }: TextViewerProps) {
  const { content, isLoading, hasError } = useRemoteText(contentUrl);

  const formattedJson = useMemo(() => {
    if (type !== "json" || !content) return null;
    try {
      return JSON.stringify(JSON.parse(content), null, 2);
    } catch {
      return content;
    }
  }, [type, content]);

  if (isLoading) {
    return <Skeleton className={cn("h-32 w-full rounded-lg", className)} />;
  }

  if (hasError || !content) {
    return (
      <div
        className={cn(
          "flex flex-col items-center justify-center gap-2 py-12 text-muted-foreground border rounded-lg",
          className
        )}
      >
        <AlertCircle className="h-8 w-8" />
        <p className="text-sm">Failed to load content</p>
      </div>
    );
  }

  if (type === "json" && formattedJson) {
    return (
      <div className={cn("overflow-auto", className)} style={{ maxHeight }}>
        <CodeBlock code={formattedJson} language="json" showLineNumbers={false} />
      </div>
    );
  }

  return (
    <div
      className={cn("overflow-auto rounded-lg border bg-muted/30 p-4", className)}
      style={{ maxHeight }}
    >
      <pre className="text-sm font-mono whitespace-pre-wrap break-words">{content}</pre>
    </div>
  );
}
