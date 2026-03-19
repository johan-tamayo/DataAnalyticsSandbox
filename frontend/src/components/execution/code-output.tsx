"use client";

import { CodeBlock } from "@/components/chat/code-block";
import { ExecutionStatus } from "./execution-status";
import type { CodeExecution } from "@/lib/store/chat-store";

interface CodeOutputProps {
  execution: CodeExecution;
}

export function CodeOutput({ execution }: CodeOutputProps) {
  return (
    <div className="my-4">
      <div className="mb-2">
        <span className="text-sm font-semibold text-muted-foreground">Generated Code:</span>
      </div>
      <CodeBlock code={execution.code} language="python" showLineNumbers={false} />
      <ExecutionStatus execution={execution} />
    </div>
  );
}
