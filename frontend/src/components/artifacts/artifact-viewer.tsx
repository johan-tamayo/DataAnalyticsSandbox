"use client";

import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Download, Maximize2 } from "lucide-react";
import { ArtifactRenderer } from "./artifact-renderer";
import { ArtifactDetailDialog } from "./artifact-detail-dialog";
import { getArtifactIcon, getArtifactLabel, hasPreview } from "./artifact-utils";
import type { Artifact } from "@/types/artifacts";

interface ArtifactViewerProps {
  artifact: Artifact;
}

export function ArtifactViewer({ artifact }: ArtifactViewerProps) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const showPreview = hasPreview(artifact.type);

  return (
    <>
      <Card className="my-4 p-4">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
              {getArtifactIcon(artifact.type, "md", "text-primary")}
            </div>
            <div>
              <div className="font-semibold text-sm">{artifact.title}</div>
              <Badge variant="secondary" className="mt-1 text-xs">
                {getArtifactLabel(artifact.type)}
              </Badge>
            </div>
          </div>
          <div className="flex items-center gap-1">
            {showPreview && (
              <Button
                size="icon-sm"
                variant="ghost"
                onClick={() => setDialogOpen(true)}
                title="Expand"
              >
                <Maximize2 className="h-4 w-4" />
              </Button>
            )}
            <Button
              size="icon-sm"
              variant="ghost"
              onClick={() => window.open(artifact.contentUrl, "_blank")}
              title="Download"
            >
              <Download className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {showPreview && <ArtifactRenderer artifact={artifact} mode="inline" className="mt-3" />}
      </Card>

      <ArtifactDetailDialog artifact={artifact} open={dialogOpen} onOpenChange={setDialogOpen} />
    </>
  );
}
