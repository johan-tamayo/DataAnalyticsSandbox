"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";
import { Skeleton } from "@/components/ui/skeleton";
import { AlertCircle } from "lucide-react";
import { useHtmlBlobUrl } from "@/hooks/use-html-blob-url";

interface PlotViewerProps {
  type: string;
  contentUrl: string;
  title: string;
  className?: string;
  height?: string;
}

export function PlotViewer({
  type,
  contentUrl,
  title,
  className,
  height = "400px",
}: PlotViewerProps) {
  const [imgLoading, setImgLoading] = useState(true);
  const [imgError, setImgError] = useState(false);

  const isHtml = type === "plot_html";
  const {
    blobUrl,
    isLoading: htmlLoading,
    hasError: htmlError,
  } = useHtmlBlobUrl(contentUrl, isHtml);

  if (isHtml) {
    return (
      <div className={cn("relative rounded-lg overflow-hidden border", className)}>
        {htmlLoading && <Skeleton className="absolute inset-0 z-10 rounded-lg" />}
        {htmlError ? (
          <div className="flex flex-col items-center justify-center gap-2 py-12 text-muted-foreground">
            <AlertCircle className="h-8 w-8" />
            <p className="text-sm">Failed to load interactive plot</p>
          </div>
        ) : blobUrl ? (
          <iframe
            src={blobUrl}
            title={title}
            className="w-full border-0"
            style={{ height }}
            sandbox="allow-scripts allow-same-origin"
          />
        ) : null}
      </div>
    );
  }

  return (
    <div
      className={cn(
        "relative rounded-lg overflow-hidden border bg-muted/30 flex items-center justify-center",
        className
      )}
    >
      {imgLoading && <Skeleton className="absolute inset-0 z-10 rounded-lg" />}
      {imgError ? (
        <div className="flex flex-col items-center justify-center gap-2 py-12 text-muted-foreground">
          <AlertCircle className="h-8 w-8" />
          <p className="text-sm">Failed to load image</p>
        </div>
      ) : (
        /* eslint-disable-next-line @next/next/no-img-element */
        <img
          src={contentUrl}
          alt={title}
          className="max-w-full h-auto"
          style={{ maxHeight: height }}
          onLoad={() => setImgLoading(false)}
          onError={() => {
            setImgLoading(false);
            setImgError(true);
          }}
        />
      )}
    </div>
  );
}
