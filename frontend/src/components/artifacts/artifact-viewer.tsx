"use client";

import { Card } from "@/components/ui/card";
import { Download, Image as ImageIcon, Table, FileCode } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Artifact } from "@/lib/store/chat-store";

interface ArtifactViewerProps {
  artifact: Artifact;
}

export function ArtifactViewer({ artifact }: ArtifactViewerProps) {
  const handleDownload = () => {
    window.open(artifact.content_url, "_blank");
  };

  const canPreview = ["png", "svg", "jpg", "jpeg", "gif"].includes(artifact.type.toLowerCase());

  const renderIcon = () => {
    if (artifact.type.includes("image") || artifact.type === "png" || artifact.type === "svg") {
      return <ImageIcon className="h-5 w-5 text-primary" />;
    }
    if (artifact.type === "table" || artifact.type === "csv") {
      return <Table className="h-5 w-5 text-primary" />;
    }
    return <FileCode className="h-5 w-5 text-primary" />;
  };

  return (
    <Card className="my-4 p-4">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          {renderIcon()}
          <div>
            <div className="font-semibold">{artifact.title}</div>
            <div className="text-xs text-muted-foreground">{artifact.type.toUpperCase()}</div>
          </div>
        </div>
        <Button size="sm" variant="outline" onClick={handleDownload}>
          <Download className="h-4 w-4 mr-1" />
          Download
        </Button>
      </div>

      {canPreview && (
        <div className="mt-4 border rounded-lg overflow-hidden bg-muted/30">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={artifact.content_url} alt={artifact.title} className="w-full h-auto" />
        </div>
      )}
    </Card>
  );
}
