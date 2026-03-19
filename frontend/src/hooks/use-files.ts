/**
 * Custom hooks for file API operations
 */
import { $api, queryClient } from "@/lib/api/query-client";
import { toast } from "sonner";
import type { UploadedFile } from "@/types/file";
import type { QueryResult } from "@/types/common";

export function useSessionFiles(sessionId: string): QueryResult<UploadedFile[]> {
  const { data, isLoading, error } = $api.useQuery("get", "/api/sessions/{session_id}/files", {
    params: { path: { session_id: sessionId } },
  }) as QueryResult<UploadedFile[]>;

  return { data, isLoading, error };
}

export function useFileMutations(sessionId: string) {
  const deleteFileMutation = $api.useMutation("delete", "/api/files/{file_id}", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/files"],
      });
      toast.success("File deleted successfully");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to delete file: " + message);
    },
  });

  return {
    deleteFile: (fileId: string) =>
      deleteFileMutation.mutate({
        params: { path: { file_id: fileId } },
      }),
    isDeleting: deleteFileMutation.isPending,
  };
}
