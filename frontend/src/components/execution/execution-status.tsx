"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { CheckCircle, XCircle, Loader2, Clock, RotateCcw } from "lucide-react";
import type { CodeExecution } from "@/types/artifacts";

interface StatusConfig {
  icon: typeof CheckCircle;
  label: string;
  variant: "default" | "secondary" | "destructive";
  color: string;
  bgColor?: string;
  animate?: boolean;
}

const STATUS_CONFIG: Record<CodeExecution["status"], StatusConfig> = {
  pending: {
    icon: Clock,
    label: "Pending",
    variant: "secondary",
    color: "text-muted-foreground",
  },
  running: {
    icon: Loader2,
    label: "Running",
    variant: "default",
    color: "text-blue-500",
    animate: true,
  },
  success: {
    icon: CheckCircle,
    label: "Success",
    variant: "default",
    color: "text-green-500",
    bgColor: "bg-green-600",
  },
  failed: {
    icon: XCircle,
    label: "Failed",
    variant: "destructive",
    color: "text-destructive",
  },
};

interface ExecutionStatusProps {
  execution: CodeExecution;
  onRetry?: () => void;
}

export function ExecutionStatus({ execution, onRetry }: ExecutionStatusProps) {
  const config = STATUS_CONFIG[execution.status];
  const Icon = config.icon;

  return (
    <div className="my-4 p-4 rounded-lg border bg-card">
      <div className="flex items-center justify-between mb-3">
        <Badge variant={config.variant} className={`gap-1 ${config.bgColor || ""}`}>
          <Icon className={`h-3 w-3 ${config.animate ? "animate-spin" : ""}`} />
          {config.label}
        </Badge>
        <div className="flex items-center gap-2">
          {execution.execution_time_ms && (
            <span className="text-xs text-muted-foreground">{execution.execution_time_ms}ms</span>
          )}
          {execution.status === "failed" && onRetry && (
            <Button variant="outline" size="sm" onClick={onRetry} className="gap-1 h-7 text-xs">
              <RotateCcw className="h-3 w-3" />
              Retry
            </Button>
          )}
        </div>
      </div>

      {execution.stdout && (
        <div className="mt-2">
          <div className="text-xs font-semibold text-muted-foreground mb-1">Output:</div>
          <pre className="text-xs bg-muted p-2 rounded overflow-x-auto max-h-60 overflow-y-auto">
            {execution.stdout}
          </pre>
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
