"use client";

import { useState } from "react";
import { format } from "date-fns";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { ArrowRight, Plus, Minus, MessageSquare, FileText, BarChart3, Code2 } from "lucide-react";
import { useCompareVersions } from "@/hooks/use-versions";
import type { components } from "@/types/api";

type VersionResponse = components["schemas"]["VersionResponse"];

interface VersionCompareDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  versions: VersionResponse[];
  initialVersionId?: string;
}

interface DiffCategory {
  added_in_v2: string[];
  removed_in_v2: string[];
  total_v1: number;
  total_v2: number;
}

export function VersionCompareDialog({
  open,
  onOpenChange,
  versions,
  initialVersionId,
}: VersionCompareDialogProps) {
  const [selectedV1, setSelectedV1] = useState<string | null>(initialVersionId ?? null);
  const [selectedV2, setSelectedV2] = useState<string | null>(null);

  const { data: comparison, isLoading } = useCompareVersions(selectedV1, selectedV2);

  const differences = comparison?.differences as Record<string, DiffCategory> | undefined;

  const v1Name = versions.find((v) => v.id === selectedV1)?.name;
  const v2Name = versions.find((v) => v.id === selectedV2)?.name;

  const categories = [
    { key: "messages", label: "Messages", icon: <MessageSquare className="h-4 w-4" /> },
    { key: "files", label: "Files", icon: <FileText className="h-4 w-4" /> },
    { key: "artifacts", label: "Artifacts", icon: <BarChart3 className="h-4 w-4" /> },
    { key: "executions", label: "Executions", icon: <Code2 className="h-4 w-4" /> },
  ];

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Compare Versions</DialogTitle>
          <DialogDescription>See what changed between two snapshots.</DialogDescription>
        </DialogHeader>

        <div className="flex items-center gap-3 mt-2">
          <div className="flex-1 min-w-0">
            <label className="text-xs font-medium text-muted-foreground mb-1 block">
              Base version
            </label>
            <Select
              value={selectedV1 ?? undefined}
              onValueChange={(val) => setSelectedV1(val as string)}
            >
              <SelectTrigger className="w-full">
                {v1Name ? (
                  <span className="truncate">{v1Name}</span>
                ) : (
                  <SelectValue placeholder="Select version..." />
                )}
              </SelectTrigger>
              <SelectContent>
                {versions.map((v) => (
                  <SelectItem key={v.id} value={v.id}>
                    {v.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <ArrowRight className="h-4 w-4 text-muted-foreground mt-5 shrink-0" />

          <div className="flex-1 min-w-0">
            <label className="text-xs font-medium text-muted-foreground mb-1 block">
              Compare with
            </label>
            <Select
              value={selectedV2 ?? undefined}
              onValueChange={(val) => setSelectedV2(val as string)}
            >
              <SelectTrigger className="w-full">
                {v2Name ? (
                  <span className="truncate">{v2Name}</span>
                ) : (
                  <SelectValue placeholder="Select version..." />
                )}
              </SelectTrigger>
              <SelectContent>
                {versions
                  .filter((v) => v.id !== selectedV1)
                  .map((v) => (
                    <SelectItem key={v.id} value={v.id}>
                      {v.name}
                    </SelectItem>
                  ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        {selectedV1 && selectedV2 && (
          <>
            <Separator className="my-2" />

            {isLoading ? (
              <div className="space-y-3">
                <Skeleton className="h-12 w-full rounded-lg" />
                <Skeleton className="h-12 w-full rounded-lg" />
                <Skeleton className="h-12 w-full rounded-lg" />
                <Skeleton className="h-12 w-full rounded-lg" />
              </div>
            ) : differences ? (
              <div className="space-y-2">
                {categories.map(({ key, label, icon }) => {
                  const diff = differences[key];
                  if (!diff) return null;
                  const added = diff.added_in_v2.length;
                  const removed = diff.removed_in_v2.length;

                  return (
                    <div
                      key={key}
                      className="flex items-center justify-between rounded-lg border p-3"
                    >
                      <div className="flex items-center gap-2">
                        <span className="text-muted-foreground">{icon}</span>
                        <span className="text-sm font-medium">{label}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        {added > 0 && (
                          <Badge
                            variant="outline"
                            className="gap-1 text-green-600 border-green-200 bg-green-50 dark:text-green-400 dark:border-green-800 dark:bg-green-950"
                          >
                            <Plus className="h-3 w-3" />
                            {added}
                          </Badge>
                        )}
                        {removed > 0 && (
                          <Badge
                            variant="outline"
                            className="gap-1 text-red-600 border-red-200 bg-red-50 dark:text-red-400 dark:border-red-800 dark:bg-red-950"
                          >
                            <Minus className="h-3 w-3" />
                            {removed}
                          </Badge>
                        )}
                        {added === 0 && removed === 0 && (
                          <span className="text-xs text-muted-foreground">No changes</span>
                        )}
                        <span className="text-xs text-muted-foreground ml-1">
                          {diff.total_v1} → {diff.total_v2}
                        </span>
                      </div>
                    </div>
                  );
                })}

                {!!comparison?.version_1 && !!comparison?.version_2 && (
                  <div className="text-[11px] text-muted-foreground mt-2 flex justify-between">
                    <span>
                      {(comparison.version_1 as { name: string }).name} (
                      {format(
                        new Date((comparison.version_1 as { created_at: string }).created_at),
                        "MMM d, HH:mm"
                      )}
                      )
                    </span>
                    <span>
                      {(comparison.version_2 as { name: string }).name} (
                      {format(
                        new Date((comparison.version_2 as { created_at: string }).created_at),
                        "MMM d, HH:mm"
                      )}
                      )
                    </span>
                  </div>
                )}
              </div>
            ) : null}
          </>
        )}

        {(!selectedV1 || !selectedV2) && (
          <p className="text-sm text-muted-foreground text-center py-6">
            Select two versions to see their differences.
          </p>
        )}
      </DialogContent>
    </Dialog>
  );
}
