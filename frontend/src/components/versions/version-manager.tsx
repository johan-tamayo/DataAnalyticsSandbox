"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { History, Plus } from "lucide-react";
import { useVersions, useVersionMutations } from "@/hooks/use-versions";
import { VersionCard } from "./version-card";
import { CreateVersionDialog } from "./create-version-dialog";
import { VersionCompareDialog } from "./version-compare-dialog";

interface VersionManagerProps {
  sessionId: string;
  className?: string;
}

export function VersionManager({ sessionId, className }: VersionManagerProps) {
  const { data: versions, isLoading } = useVersions(sessionId);
  const { createVersion, restoreVersion, deleteVersion, isCreating, isRestoring } =
    useVersionMutations(sessionId);

  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [compareDialogOpen, setCompareDialogOpen] = useState(false);
  const [compareInitialId, setCompareInitialId] = useState<string | undefined>();

  const handleCompare = (versionId: string) => {
    setCompareInitialId(versionId);
    setCompareDialogOpen(true);
  };

  const count = versions?.length ?? 0;

  return (
    <>
      <Card className={className}>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                Versions
                {count > 0 && <Badge variant="secondary">{count}</Badge>}
              </CardTitle>
              <CardDescription>Snapshot &amp; restore session state</CardDescription>
            </div>
            <Button size="sm" onClick={() => setCreateDialogOpen(true)}>
              <Plus className="h-4 w-4 mr-1" />
              Snapshot
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading && (
            <div className="space-y-3">
              <Skeleton className="h-20 w-full rounded-lg" />
              <Skeleton className="h-20 w-full rounded-lg" />
            </div>
          )}

          {!isLoading && count === 0 && (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <History className="h-8 w-8 mb-2 opacity-50" />
              <p className="text-sm">No snapshots yet</p>
              <p className="text-xs mt-1">Create a snapshot to save your progress</p>
            </div>
          )}

          {!isLoading && count > 0 && (
            <ScrollArea className="h-[400px] pr-1">
              <div className="space-y-2">
                {versions!.map((version) => (
                  <VersionCard
                    key={version.id}
                    version={version}
                    onRestore={restoreVersion}
                    onCompare={handleCompare}
                    onDelete={deleteVersion}
                    isRestoring={isRestoring}
                  />
                ))}
              </div>
            </ScrollArea>
          )}
        </CardContent>
      </Card>

      <CreateVersionDialog
        open={createDialogOpen}
        onOpenChange={setCreateDialogOpen}
        onSubmit={createVersion}
        isSubmitting={isCreating}
      />

      <VersionCompareDialog
        open={compareDialogOpen}
        onOpenChange={setCompareDialogOpen}
        versions={versions ?? []}
        initialVersionId={compareInitialId}
      />
    </>
  );
}
