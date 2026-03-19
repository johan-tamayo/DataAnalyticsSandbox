/**
 * Custom hooks for session API operations
 */
import { useQuery } from "@tanstack/react-query";
import { $api, queryClient } from "@/lib/api/query-client";
import { toast } from "sonner";
import { Session, RecentSession, CreateSessionInput, UpdateSessionInput } from "@/types/session";
import { QueryResult } from "@/types/common";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function useRecentSessions(limit = 10): QueryResult<RecentSession[]> {
  const { data, isLoading, error } = useQuery<RecentSession[]>({
    queryKey: ["get", "/api/sessions/recent", limit],
    queryFn: async () => {
      const res = await fetch(`${API_URL}/api/sessions/recent?limit=${limit}`);
      if (!res.ok) throw new Error("Failed to fetch recent sessions");
      return res.json();
    },
  });

  return { data, isLoading, error: error as Error | null };
}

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
  const invalidateRecentSessions = () =>
    queryClient.invalidateQueries({ queryKey: ["get", "/api/sessions/recent"] });

  const createSessionMutation = $api.useMutation("post", "/api/projects/{project_id}/sessions", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/projects/{project_id}/sessions"],
      });
      invalidateRecentSessions();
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
      invalidateRecentSessions();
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
      invalidateRecentSessions();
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
