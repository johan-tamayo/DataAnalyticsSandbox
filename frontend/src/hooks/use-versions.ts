/**
 * Custom hooks for version API operations
 */
import { $api, queryClient } from "@/lib/api/query-client";
import { toast } from "sonner";
import { QueryResult } from "@/types/common";
import type { components } from "@/types/api";

type VersionResponse = components["schemas"]["VersionResponse"];

export function useVersions(sessionId: string): QueryResult<VersionResponse[]> {
  const { data, isLoading, error } = $api.useQuery("get", "/api/sessions/{session_id}/versions", {
    params: { path: { session_id: sessionId } },
  }) as QueryResult<VersionResponse[]>;

  return { data, isLoading, error };
}

export function useVersionDetail(versionId: string | null) {
  return $api.useQuery("get", "/api/versions/{version_id}/detail", {
    params: { path: { version_id: versionId! } },
    queryOptions: { enabled: !!versionId },
  });
}

export function useCompareVersions(versionId1: string | null, versionId2: string | null) {
  return $api.useQuery("get", "/api/versions/{version_id_1}/compare/{version_id_2}", {
    params: {
      path: {
        version_id_1: versionId1!,
        version_id_2: versionId2!,
      },
    },
    queryOptions: { enabled: !!versionId1 && !!versionId2 },
  });
}

export function useVersionMutations(sessionId: string) {
  const createVersionMutation = $api.useMutation("post", "/api/sessions/{session_id}/versions", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/versions"],
      });
      toast.success("Version snapshot created");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to create version: " + message);
    },
  });

  const restoreVersionMutation = $api.useMutation("post", "/api/versions/{version_id}/restore", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/versions"],
      });
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/messages"],
      });
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/files"],
      });
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/artifacts"],
      });
      toast.success("Session restored to snapshot");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to restore version: " + message);
    },
  });

  const deleteVersionMutation = $api.useMutation("delete", "/api/versions/{version_id}", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/versions"],
      });
      toast.success("Version deleted");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to delete version: " + message);
    },
  });

  return {
    createVersion: (data: { name: string; description?: string }) =>
      createVersionMutation.mutate({
        params: { path: { session_id: sessionId } },
        body: data,
      }),
    restoreVersion: (versionId: string) =>
      restoreVersionMutation.mutate({
        params: { path: { version_id: versionId } },
      }),
    deleteVersion: (versionId: string) =>
      deleteVersionMutation.mutate({
        params: { path: { version_id: versionId } },
      }),
    isCreating: createVersionMutation.isPending,
    isRestoring: restoreVersionMutation.isPending,
    isDeleting: deleteVersionMutation.isPending,
  };
}
