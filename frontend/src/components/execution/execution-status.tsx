"use client";

import { Badge } from "@/components/ui/badge";
import { CheckCircle, XCircle, Loader2, Clock } from "lucide-react";
import type { CodeExecution } from "@/lib/store/chat-store";

interface ExecutionStatusProps {
  execution: CodeExecution;
}

export function ExecutionStatus({ execution }: ExecutionStatusProps) {
  const statusConfig = {
    pending: {
      icon: Clock,
      label: "Pending",
      variant: "secondary" as const,
      color: "text-gray-500",
    },
    running: {
      icon: Loader2,
      label: "Running",
      variant: "default" as const,
      color: "text-blue-500",
      animate: true,
    },
    success: {
      icon: CheckCircle,
      label: "Success",
      variant: "default" as const,
      color: "text-green-500",
      bgColor: "bg-green-600",
    },
    failed: {
      icon: XCircle,
      label: "Failed",
      variant: "destructive" as const,
      color: "text-red-500",
    },
  };

  const config = statusConfig[execution.status];
  const Icon = config.icon;

  return (
    <div className="my-4 p-4 rounded-lg border bg-card">
      <div className="flex items-center justify-between mb-3">
        <Badge variant={config.variant} className={`gap-1 ${config.bgColor || ""}`}>
          <Icon className={`h-3 w-3 ${config.animate ? "animate-spin" : ""}`} />
          {config.label}
        </Badge>
        {execution.execution_time_ms && (
          <span className="text-xs text-muted-foreground">{execution.execution_time_ms}ms</span>
        )}
      </div>

      {execution.stdout && (
        <div className="mt-2">
          <div className="text-xs font-semibold text-muted-foreground mb-1">Output:</div>
          <pre className="text-xs bg-muted p-2 rounded overflow-x-auto">{execution.stdout}</pre>
        </div>
      )}

      {execution.stderr && (
        <div className="mt-2">
          <div className="text-xs font-semibold text-yellow-600 mb-1">Warnings:</div>
          <pre className="text-xs bg-yellow-50 dark:bg-yellow-950/20 p-2 rounded overflow-x-auto text-yellow-800 dark:text-yellow-200">
            {execution.stderr}
          </pre>
        </div>
      )}

      {execution.error && (
        <div className="mt-2">
          <div className="text-xs font-semibold text-destructive mb-1">Error:</div>
          <pre className="text-xs bg-destructive/10 p-2 rounded overflow-x-auto text-destructive">
            {execution.error}
          </pre>
        </div>
      )}
    </div>
  );
}
