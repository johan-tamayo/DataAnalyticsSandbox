"use client";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Download } from "lucide-react";
import { ArtifactRenderer } from "./artifact-renderer";
import { getArtifactIcon, getArtifactLabel } from "./artifact-utils";
import type { Artifact } from "@/types/artifacts";

interface ArtifactDetailDialogProps {
  artifact: Artifact | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ArtifactDetailDialog({ artifact, open, onOpenChange }: ArtifactDetailDialogProps) {
  if (!artifact) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-5xl max-h-[90vh]">
        <DialogHeader>
          <div className="flex items-center justify-between pr-8">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/10 text-primary">
                {getArtifactIcon(artifact.type)}
              </div>
              <div>
                <DialogTitle>{artifact.title}</DialogTitle>
                <div className="flex items-center gap-2 mt-1">
                  <Badge variant="secondary" className="text-xs">
                    {getArtifactLabel(artifact.type)}
                  </Badge>
                  {artifact.filename && (
                    <span className="text-xs text-muted-foreground">{artifact.filename}</span>
                  )}
                </div>
              </div>
            </div>
            <Button
              size="sm"
              variant="outline"
              onClick={() => window.open(artifact.contentUrl, "_blank")}
            >
              <Download className="h-4 w-4 mr-1" />
              Download
            </Button>
          </div>
        </DialogHeader>
        <div className="mt-2">
          <ArtifactRenderer artifact={artifact} mode="detail" />
        </div>
      </DialogContent>
    </Dialog>
  );
}
