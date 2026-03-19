"use client";

import { useCallback, useState } from "react";
import { useDropzone, type FileRejection } from "react-dropzone";
import { Upload, File, AlertCircle, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Progress } from "@/components/ui/progress";
import { queryClient } from "@/lib/api/query-client";

interface FileUploadProps {
  sessionId: string;
  onUploadSuccess?: (fileId: string) => void;
  onUploadComplete?: () => void;
  maxFiles?: number;
  maxSizeMB?: number;
  className?: string;
}

const ACCEPTED_FILE_TYPES = {
  "text/csv": [".csv"],
  "text/tab-separated-values": [".tsv"],
  "application/vnd.ms-excel": [".xls"],
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
};

export function FileUpload({
  sessionId,
  onUploadSuccess,
  onUploadComplete,
  maxFiles = 10,
  maxSizeMB = 100,
  className,
}: FileUploadProps) {
  const [uploadProgress, setUploadProgress] = useState<Record<string, number>>({});
  const [uploadErrors, setUploadErrors] = useState<Record<string, string>>({});
  const [isUploading, setIsUploading] = useState(false);

  const uploadFile = useCallback(
    async (file: File) => {
      const fileKey = file.name;
      setUploadProgress((prev) => ({ ...prev, [fileKey]: 0 }));
      setUploadErrors((prev) => {
        const newErrors = { ...prev };
        delete newErrors[fileKey];
        return newErrors;
      });

      try {
        const formData = new FormData();
        formData.append("file", file);

        const xhr = new XMLHttpRequest();

        xhr.upload.addEventListener("progress", (e) => {
          if (e.lengthComputable) {
            const progress = Math.round((e.loaded / e.total) * 100);
            setUploadProgress((prev) => ({ ...prev, [fileKey]: progress }));
          }
        });

        const uploadPromise = new Promise<string>((resolve, reject) => {
          xhr.addEventListener("load", () => {
            if (xhr.status >= 200 && xhr.status < 300) {
              try {
                const response = JSON.parse(xhr.responseText);
                resolve(response.id);
              } catch {
                reject(new Error("Invalid response format"));
              }
            } else {
              try {
                const error = JSON.parse(xhr.responseText);
                reject(new Error(error.detail || "Upload failed"));
              } catch {
                reject(new Error(`Upload failed with status ${xhr.status}`));
              }
            }
          });

          xhr.addEventListener("error", () => {
            reject(new Error("Network error during upload"));
          });

          xhr.addEventListener("abort", () => {
            reject(new Error("Upload cancelled"));
          });

          const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
          xhr.open("POST", `${apiUrl}/api/sessions/${sessionId}/files`);
          xhr.send(formData);
        });

        const fileId = await uploadPromise;
        setUploadProgress((prev) => {
          const newProgress = { ...prev };
          delete newProgress[fileKey];
          return newProgress;
        });

        // Invalidate the file list query to refresh the Files tab
        queryClient.invalidateQueries({
          queryKey: [
            "get",
            "/api/sessions/{session_id}/files",
            { params: { path: { session_id: sessionId } } },
          ],
        });

        onUploadSuccess?.(fileId);
        return fileId;
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : "Upload failed";
        setUploadErrors((prev) => ({ ...prev, [fileKey]: errorMessage }));
        setUploadProgress((prev) => {
          const newProgress = { ...prev };
          delete newProgress[fileKey];
          return newProgress;
        });
        throw error;
      }
    },
    [sessionId, onUploadSuccess]
  );

  const onDrop = useCallback(
    async (acceptedFiles: File[], rejectedFiles: FileRejection[]) => {
      if (rejectedFiles.length > 0) {
        rejectedFiles.forEach((rejected) => {
          const error =
            rejected.errors[0]?.code === "file-too-large"
              ? `File is too large. Maximum size is ${maxSizeMB}MB`
              : rejected.errors[0]?.code === "file-invalid-type"
                ? "Invalid file type. Only CSV, TSV, and Excel files are supported"
                : "File rejected";

          setUploadErrors((prev) => ({
            ...prev,
            [rejected.file.name]: error,
          }));
        });
      }

      if (acceptedFiles.length === 0) return;

      setIsUploading(true);

      try {
        await Promise.all(acceptedFiles.map((file) => uploadFile(file)));
        onUploadComplete?.();
      } catch (error) {
        console.error("Upload error:", error);
      } finally {
        setIsUploading(false);
      }
    },
    [uploadFile, maxSizeMB, onUploadComplete]
  );

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: ACCEPTED_FILE_TYPES,
    maxFiles,
    maxSize: maxSizeMB * 1024 * 1024,
    disabled: isUploading,
  });

  const hasProgress = Object.keys(uploadProgress).length > 0;
  const hasErrors = Object.keys(uploadErrors).length > 0;

  return (
    <div className={cn("space-y-4", className)}>
      <div
        {...getRootProps()}
        className={cn(
          "relative rounded-lg border-2 border-dashed p-8 transition-colors cursor-pointer",
          "hover:border-primary/50 hover:bg-accent/50",
          isDragActive && !isDragReject && "border-primary bg-accent",
          isDragReject && "border-destructive bg-destructive/10",
          isUploading && "opacity-50 cursor-not-allowed"
        )}
      >
        <input {...getInputProps()} />
        <div className="flex flex-col items-center justify-center gap-4 text-center">
          {isUploading ? (
            <Loader2 className="h-12 w-12 animate-spin text-muted-foreground" />
          ) : (
            <Upload className="h-12 w-12 text-muted-foreground" />
          )}
          <div className="space-y-2">
            <p className="text-sm font-medium">
              {isDragActive
                ? isDragReject
                  ? "Invalid file type"
                  : "Drop files here"
                : "Drag & drop files here"}
            </p>
            <p className="text-xs text-muted-foreground">
              or click to browse (CSV, TSV, Excel files up to {maxSizeMB}MB)
            </p>
          </div>
          {!isUploading && (
            <Button variant="secondary" size="sm" type="button">
              <File className="mr-2 h-4 w-4" />
              Select Files
            </Button>
          )}
        </div>
      </div>

      {hasProgress && (
        <div className="space-y-2">
          {Object.entries(uploadProgress).map(([filename, progress]) => (
            <div key={filename} className="space-y-1">
              <div className="flex items-center justify-between text-sm">
                <span className="truncate font-medium">{filename}</span>
                <span className="text-muted-foreground">{progress}%</span>
              </div>
              <Progress value={progress} className="h-2" />
            </div>
          ))}
        </div>
      )}

      {hasErrors && (
        <div className="space-y-2">
          {Object.entries(uploadErrors).map(([filename, error]) => (
            <Alert key={filename} variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                <span className="font-medium">{filename}:</span> {error}
              </AlertDescription>
            </Alert>
          ))}
        </div>
      )}
    </div>
  );
}
