/**
 * Custom hooks for session API operations
 */
import { $api, queryClient } from "@/lib/api/query-client";
import { toast } from "sonner";
import { Session, CreateSessionInput, UpdateSessionInput } from "@/types/session";
import { QueryResult } from "@/types/common";

export function useSessions(projectId: string): QueryResult<Session[]> {
  const { data, isLoading, error } = $api.useQuery("get", "/api/projects/{project_id}/sessions", {
    params: { path: { project_id: projectId } },
  }) as QueryResult<Session[]>;

  return { data, isLoading, error };
}

export function useSession(sessionId: string): QueryResult<Session> {
  const { data, isLoading, error } = $api.useQuery("get", "/api/sessions/{session_id}", {
    params: { path: { session_id: sessionId } },
  }) as QueryResult<Session>;

  return { data, isLoading, error };
}

export function useSessionMutations() {
  const createSessionMutation = $api.useMutation("post", "/api/projects/{project_id}/sessions", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/projects/{project_id}/sessions"],
      });
      toast.success("Session created successfully");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to create session: " + message);
    },
  });

  const updateSessionMutation = $api.useMutation("put", "/api/sessions/{session_id}", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/projects/{project_id}/sessions"],
      });
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}"],
      });
      toast.success("Session updated successfully");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to update session: " + message);
    },
  });

  const deleteSessionMutation = $api.useMutation("delete", "/api/sessions/{session_id}", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/projects/{project_id}/sessions"],
      });
      toast.success("Session deleted successfully");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to delete session: " + message);
    },
  });

  return {
    createSession: (data: CreateSessionInput) => {
      createSessionMutation.mutate(
        {
          params: { path: { project_id: data.projectId } },
          body: {
            name: data.name,
            description: data.description,
          },
        },
        {
          onSuccess: (response) => {
            if (data.onSuccess && response.id) {
              data.onSuccess(response.id);
            }
          },
        }
      );
    },
    updateSession: (data: UpdateSessionInput) =>
      updateSessionMutation.mutate({
        params: { path: { session_id: data.sessionId } },
        body: {
          name: data.name,
          description: data.description,
        },
      }),
    deleteSession: (sessionId: string) =>
      deleteSessionMutation.mutate({
        params: { path: { session_id: sessionId } },
      }),
    isCreating: createSessionMutation.isPending,
    isUpdating: updateSessionMutation.isPending,
    isDeleting: deleteSessionMutation.isPending,
  };
}
