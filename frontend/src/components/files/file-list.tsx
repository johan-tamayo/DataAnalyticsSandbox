"use client";

import { FileCard } from "./file-card";
import { useSessionFiles, useFileMutations } from "@/hooks/use-files";
import { Skeleton } from "@/components/ui/skeleton";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { AlertCircle, FileX } from "lucide-react";

interface FileListProps {
  sessionId: string;
  onFilePreview?: (fileId: string) => void;
  className?: string;
}

export function FileList({ sessionId, onFilePreview, className }: FileListProps) {
  const { data: files, isLoading, error } = useSessionFiles(sessionId);
  const { deleteFile, isDeleting } = useFileMutations(sessionId);

  if (isLoading) {
    return (
      <div className={className}>
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="p-4 border rounded-lg">
              <div className="flex items-start gap-4">
                <Skeleton className="h-10 w-10 rounded" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-4 w-3/4" />
                  <Skeleton className="h-3 w-1/2" />
                  <div className="flex gap-2">
                    <Skeleton className="h-5 w-20" />
                    <Skeleton className="h-5 w-20" />
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={className}>
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>Failed to load files. Please try refreshing the page.</AlertDescription>
        </Alert>
      </div>
    );
  }

  if (!files || files.length === 0) {
    return (
      <div className={className}>
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <FileX className="h-12 w-12 text-muted-foreground mb-4" />
          <p className="text-sm font-medium text-muted-foreground">No files uploaded yet</p>
          <p className="text-xs text-muted-foreground mt-1">
            Upload CSV, TSV, or Excel files to get started
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={className}>
      <div className="space-y-3">
        {files.map((file) => (
          <FileCard
            key={file.id}
            id={file.id}
            filename={file.filename}
            originalFilename={file.original_filename}
            fileSize={file.file_size}
            mimeType={file.mime_type}
            blobUrl={file.blob_url}
            createdAt={file.created_at}
            fileMetadata={file.file_metadata}
            onDelete={deleteFile}
            onPreview={onFilePreview}
            isDeleting={isDeleting}
          />
        ))}
      </div>
    </div>
  );
}
