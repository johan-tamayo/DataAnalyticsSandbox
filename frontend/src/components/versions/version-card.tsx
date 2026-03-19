"use client";

import { useState } from "react";
import { formatDistanceToNow } from "date-fns";
import {
  MoreHorizontal,
  RotateCcw,
  GitCompareArrows,
  Trash2,
  MessageSquare,
  FileText,
  BarChart3,
  Code2,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import type { components } from "@/types/api";

type VersionResponse = components["schemas"]["VersionResponse"];

interface SnapshotCounts {
  messages: number;
  files: number;
  artifacts: number;
  executions: number;
}

function getSnapshotCounts(snapshotData: Record<string, unknown>): SnapshotCounts {
  const ids = (key: string) => {
    const val = snapshotData[key];
    return Array.isArray(val) ? val.length : 0;
  };
  return {
    messages: ids("message_ids"),
    files: ids("file_ids"),
    artifacts: ids("artifact_ids"),
    executions: ids("execution_ids"),
  };
}

interface VersionCardProps {
  version: VersionResponse;
  onRestore: (versionId: string) => void;
  onCompare: (versionId: string) => void;
  onDelete: (versionId: string) => void;
  isRestoring?: boolean;
}

export function VersionCard({
  version,
  onRestore,
  onCompare,
  onDelete,
  isRestoring,
}: VersionCardProps) {
  const [confirmRestore, setConfirmRestore] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const counts = getSnapshotCounts(version.snapshot_data);
  const timeAgo = formatDistanceToNow(new Date(version.created_at), { addSuffix: true });

  return (
    <>
      <div className="group rounded-lg border bg-card p-3 transition-colors hover:border-primary/30">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium truncate">{version.name}</p>
            {version.description && (
              <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">
                {version.description}
              </p>
            )}
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger
              render={
                <Button
                  size="icon-sm"
                  variant="ghost"
                  className="shrink-0 opacity-0 group-hover:opacity-100 transition-opacity"
                />
              }
            >
              <MoreHorizontal className="h-4 w-4" />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => setConfirmRestore(true)}>
                <RotateCcw className="h-4 w-4" />
                Restore
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => onCompare(version.id)}>
                <GitCompareArrows className="h-4 w-4" />
                Compare...
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem variant="destructive" onClick={() => setConfirmDelete(true)}>
                <Trash2 className="h-4 w-4" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        <div className="flex flex-wrap items-center gap-2 mt-2">
          <CountBadge icon={<MessageSquare className="h-3 w-3" />} count={counts.messages} />
          <CountBadge icon={<FileText className="h-3 w-3" />} count={counts.files} />
          <CountBadge icon={<BarChart3 className="h-3 w-3" />} count={counts.artifacts} />
          <CountBadge icon={<Code2 className="h-3 w-3" />} count={counts.executions} />
        </div>

        <p className="text-[11px] text-muted-foreground mt-2">{timeAgo}</p>
      </div>

      <ConfirmDialog
        open={confirmRestore}
        onOpenChange={setConfirmRestore}
        title="Restore to this version?"
        description={`This will roll back the session to "${version.name}". Messages, artifacts, and code executions created after this snapshot will be removed. This action cannot be undone.`}
        confirmLabel={isRestoring ? "Restoring..." : "Restore"}
        onConfirm={() => onRestore(version.id)}
      />

      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title="Delete this version?"
        description={`This will permanently delete the snapshot "${version.name}". Session data is not affected.`}
        confirmLabel="Delete"
        variant="destructive"
        onConfirm={() => onDelete(version.id)}
      />
    </>
  );
}

function CountBadge({ icon, count }: { icon: React.ReactNode; count: number }) {
  return (
    <Badge variant="outline" className="gap-1 text-[10px] px-1.5 h-5 font-normal">
      {icon}
      {count}
    </Badge>
  );
}
