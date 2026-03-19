"use client";

import { CodeBlock } from "@/components/chat/code-block";
import { ExecutionStatus } from "./execution-status";
import type { CodeExecution } from "@/types/artifacts";

interface CodeOutputProps {
  execution: CodeExecution;
  onRetry?: () => void;
}

export function CodeOutput({ execution, onRetry }: CodeOutputProps) {
  return (
    <div className="my-4">
      <div className="mb-2">
        <span className="text-sm font-semibold text-muted-foreground">Generated Code:</span>
      </div>
      <CodeBlock code={execution.code} language="python" showLineNumbers={false} />
      <ExecutionStatus execution={execution} onRetry={onRetry} />
    </div>
  );
}
