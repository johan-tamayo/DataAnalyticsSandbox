"use client";

import { PlotViewer } from "./plot-viewer";
import { TableViewer } from "./table-viewer";
import { TextViewer } from "./text-viewer";
import { Button } from "@/components/ui/button";
import { Download, FileCode } from "lucide-react";
import type { Artifact } from "@/types/artifacts";

type RenderMode = "inline" | "detail";

const HEIGHT_PRESETS: Record<RenderMode, { plot: string; table: string; text: string }> = {
  inline: { plot: "300px", table: "300px", text: "200px" },
  detail: {
    plot: "calc(80vh - 120px)",
    table: "calc(80vh - 120px)",
    text: "calc(80vh - 120px)",
  },
};

interface ArtifactRendererProps {
  artifact: Artifact;
  mode?: RenderMode;
  className?: string;
}

export function ArtifactRenderer({ artifact, mode = "inline", className }: ArtifactRendererProps) {
  const heights = HEIGHT_PRESETS[mode];
  const isPlot = artifact.type.startsWith("plot_");
  const isTable = artifact.type.startsWith("table_");
  const isText = artifact.type === "text" || artifact.type === "json";

  if (isPlot) {
    return (
      <PlotViewer
        type={artifact.type}
        contentUrl={artifact.contentUrl}
        title={artifact.title}
        height={heights.plot}
        className={className}
      />
    );
  }

  if (isTable) {
    return (
      <TableViewer
        type={artifact.type}
        contentUrl={artifact.contentUrl}
        title={artifact.title}
        maxHeight={heights.table}
        className={className}
      />
    );
  }

  if (isText) {
    return (
      <TextViewer
        type={artifact.type}
        contentUrl={artifact.contentUrl}
        maxHeight={heights.text}
        className={className}
      />
    );
  }

  return (
    <div className="flex flex-col items-center justify-center gap-4 py-16 text-muted-foreground">
      <FileCode className="h-12 w-12" />
      <p className="text-sm">Preview not available for this file type</p>
      <Button variant="outline" onClick={() => window.open(artifact.contentUrl, "_blank")}>
        <Download className="h-4 w-4 mr-2" />
        Download File
      </Button>
    </div>
  );
}
