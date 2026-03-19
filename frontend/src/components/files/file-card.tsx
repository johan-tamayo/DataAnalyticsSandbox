"use client";

import { formatDistanceToNow } from "date-fns";
import { FileText, Download, Trash2, Database, Columns, MoreVertical } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { useState } from "react";
import { cn, formatFileSize } from "@/lib/utils";

interface FileCardProps {
  id: string;
  filename: string;
  originalFilename: string;
  fileSize: number;
  mimeType: string;
  blobUrl: string;
  createdAt: string;
  fileMetadata?: {
    row_count?: number;
    column_count?: number;
    [key: string]: unknown;
  } | null;
  onDelete?: (fileId: string) => void;
  onPreview?: (fileId: string) => void;
  isDeleting?: boolean;
  className?: string;
}

function getFileIcon(mimeType: string) {
  if (mimeType.includes("csv") || mimeType.includes("tsv")) {
    return <FileText className="h-10 w-10 text-blue-500" />;
  }
  if (mimeType.includes("excel") || mimeType.includes("spreadsheet")) {
    return <FileText className="h-10 w-10 text-green-500" />;
  }
  return <FileText className="h-10 w-10 text-muted-foreground" />;
}

export function FileCard({
  id,
  filename,
  originalFilename,
  fileSize,
  mimeType,
  blobUrl,
  createdAt,
  fileMetadata,
  onDelete,
  onPreview,
  isDeleting = false,
  className,
}: FileCardProps) {
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);

  const handleDelete = () => {
    onDelete?.(id);
    setShowDeleteDialog(false);
  };

  const handleDownload = () => {
    window.open(blobUrl, "_blank");
  };

  const uploadedDate = new Date(createdAt);
  const timeAgo = formatDistanceToNow(uploadedDate, { addSuffix: true });

  const rows = fileMetadata?.row_count;
  const columns = fileMetadata?.column_count;

  return (
    <>
      <Card
        className={cn(
          "p-4 hover:shadow-md transition-shadow",
          isDeleting && "opacity-50 pointer-events-none",
          className
        )}
      >
        <div className="flex items-start gap-4">
          <div className="flex-shrink-0">{getFileIcon(mimeType)}</div>

          <div className="flex-1 min-w-0 space-y-2">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1 min-w-0">
                <h3
                  className="font-medium text-sm truncate cursor-pointer hover:text-primary"
                  title={originalFilename}
                  onClick={() => onPreview?.(id)}
                >
                  {originalFilename}
                </h3>
                <p className="text-xs text-muted-foreground mt-1">
                  {formatFileSize(fileSize)} • {timeAgo}
                </p>
              </div>

              <DropdownMenu>
                <DropdownMenuTrigger className="inline-flex h-8 w-8 items-center justify-center rounded-md text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50">
                  <MoreVertical className="h-4 w-4" />
                  <span className="sr-only">Open menu</span>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem onClick={handleDownload}>
                    <Download className="mr-2 h-4 w-4" />
                    Download
                  </DropdownMenuItem>
                  {onPreview && (
                    <DropdownMenuItem onClick={() => onPreview(id)}>
                      <FileText className="mr-2 h-4 w-4" />
                      Preview
                    </DropdownMenuItem>
                  )}
                  {onDelete && (
                    <>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem
                        onClick={() => setShowDeleteDialog(true)}
                        className="text-destructive focus:text-destructive"
                      >
                        <Trash2 className="mr-2 h-4 w-4" />
                        Delete
                      </DropdownMenuItem>
                    </>
                  )}
                </DropdownMenuContent>
              </DropdownMenu>
            </div>

            {(rows !== null || columns !== null) && (
              <div className="flex items-center gap-2 flex-wrap">
                {rows !== null && rows !== undefined && (
                  <Badge variant="secondary" className="text-xs">
                    <Database className="mr-1 h-3 w-3" />
                    {rows.toLocaleString()} rows
                  </Badge>
                )}
                {columns !== null && columns !== undefined && (
                  <Badge variant="secondary" className="text-xs">
                    <Columns className="mr-1 h-3 w-3" />
                    {columns} columns
                  </Badge>
                )}
              </div>
            )}
          </div>
        </div>
      </Card>

      <ConfirmDialog
        open={showDeleteDialog}
        onOpenChange={setShowDeleteDialog}
        onConfirm={handleDelete}
        title="Delete file"
        description={`Are you sure you want to delete "${originalFilename}"? This action cannot be undone.`}
        confirmLabel="Delete"
        variant="destructive"
      />
    </>
  );
}
