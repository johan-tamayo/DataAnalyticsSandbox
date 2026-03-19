"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Maximize2, BarChart3, LayoutGrid } from "lucide-react";
import { ArtifactDetailDialog } from "./artifact-detail-dialog";
import { getArtifactIcon, getArtifactLabel, getArtifactBadgeVariant } from "./artifact-utils";
import { useMergedArtifacts } from "@/hooks/use-merged-artifacts";
import { formatFileSize } from "@/lib/utils";
import { format } from "date-fns";
import type { Artifact } from "@/types/artifacts";

interface ArtifactGalleryProps {
  sessionId: string;
  className?: string;
}

function ArtifactThumbnail({ artifact, onClick }: { artifact: Artifact; onClick: () => void }) {
  const isImage = artifact.type === "plot_png" || artifact.type === "plot_svg";

  return (
    <button
      onClick={onClick}
      className="group relative w-full text-left rounded-lg border bg-card p-3 hover:bg-accent/50 hover:border-primary/30 transition-all cursor-pointer"
    >
      {isImage && (
        <div className="mb-2 rounded-md overflow-hidden border bg-muted/30 h-24 flex items-center justify-center">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={artifact.contentUrl}
            alt={artifact.title}
            className="max-h-full max-w-full object-contain"
          />
        </div>
      )}

      {!isImage && (
        <div className="mb-2 rounded-md border bg-muted/30 h-24 flex items-center justify-center">
          <div className="text-muted-foreground">{getArtifactIcon(artifact.type)}</div>
        </div>
      )}

      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          <p className="text-xs font-medium truncate">{artifact.title}</p>
          <div className="flex items-center gap-1.5 mt-1">
            <Badge
              variant={getArtifactBadgeVariant(artifact.type)}
              className="text-[10px] px-1.5 h-4"
            >
              {getArtifactLabel(artifact.type)}
            </Badge>
            {artifact.fileSize != null && (
              <span className="text-[10px] text-muted-foreground">
                {formatFileSize(artifact.fileSize)}
              </span>
            )}
          </div>
        </div>
        <Maximize2 className="h-3.5 w-3.5 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity shrink-0 mt-0.5" />
      </div>
    </button>
  );
}

function ArtifactListItem({ artifact, onClick }: { artifact: Artifact; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="group flex items-center gap-3 w-full text-left rounded-lg border bg-card p-3 hover:bg-accent/50 hover:border-primary/30 transition-all cursor-pointer"
    >
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
        {getArtifactIcon(artifact.type)}
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium truncate">{artifact.title}</p>
        <div className="flex items-center gap-2 mt-0.5">
          <span className="text-xs text-muted-foreground">{getArtifactLabel(artifact.type)}</span>
          {artifact.fileSize != null && (
            <>
              <span className="text-muted-foreground">·</span>
              <span className="text-xs text-muted-foreground">
                {formatFileSize(artifact.fileSize)}
              </span>
            </>
          )}
          {artifact.createdAt && (
            <>
              <span className="text-muted-foreground">·</span>
              <span className="text-xs text-muted-foreground">
                {format(new Date(artifact.createdAt), "HH:mm")}
              </span>
            </>
          )}
        </div>
      </div>
      <div className="flex items-center gap-1 shrink-0">
        <Maximize2 className="h-3.5 w-3.5 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
      </div>
    </button>
  );
}

export function ArtifactGallery({ sessionId, className }: ArtifactGalleryProps) {
  const { artifacts: allArtifacts, isLoading } = useMergedArtifacts(sessionId);
  const [selectedArtifact, setSelectedArtifact] = useState<Artifact | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [viewMode, setViewMode] = useState<"grid" | "list">("list");

  const handleOpen = (artifact: Artifact) => {
    setSelectedArtifact(artifact);
    setDialogOpen(true);
  };

  const totalCount = allArtifacts.length;

  return (
    <>
      <Card className={className}>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                Artifacts
                {totalCount > 0 && <Badge variant="secondary">{totalCount}</Badge>}
              </CardTitle>
              <CardDescription>Generated outputs from analysis</CardDescription>
            </div>
            {totalCount > 0 && (
              <Button
                size="icon-sm"
                variant="ghost"
                onClick={() => setViewMode((v) => (v === "grid" ? "list" : "grid"))}
                title={viewMode === "grid" ? "List view" : "Grid view"}
              >
                <LayoutGrid className="h-4 w-4" />
              </Button>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {isLoading && (
            <div className="space-y-3">
              <Skeleton className="h-16 w-full rounded-lg" />
              <Skeleton className="h-16 w-full rounded-lg" />
            </div>
          )}

          {!isLoading && totalCount === 0 && (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <BarChart3 className="h-8 w-8 mb-2 opacity-50" />
              <p className="text-sm">No artifacts yet</p>
              <p className="text-xs mt-1">Artifacts will appear here as analysis runs</p>
            </div>
          )}

          {!isLoading && totalCount > 0 && (
            <ScrollArea className="h-[400px] pr-1">
              {viewMode === "grid" ? (
                <div className="grid grid-cols-2 gap-2">
                  {allArtifacts.map((artifact) => (
                    <ArtifactThumbnail
                      key={artifact.id}
                      artifact={artifact}
                      onClick={() => handleOpen(artifact)}
                    />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {allArtifacts.map((artifact) => (
                    <ArtifactListItem
                      key={artifact.id}
                      artifact={artifact}
                      onClick={() => handleOpen(artifact)}
                    />
                  ))}
                </div>
              )}
            </ScrollArea>
          )}
        </CardContent>
      </Card>

      <ArtifactDetailDialog
        artifact={selectedArtifact}
        open={dialogOpen}
        onOpenChange={setDialogOpen}
      />
    </>
  );
}
