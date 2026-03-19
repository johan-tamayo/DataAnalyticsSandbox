/**
 * Custom hooks for share-link API operations
 */
import { $api, queryClient } from "@/lib/api/query-client";
import { toast } from "sonner";

export function useSessionShares(sessionId: string) {
  return $api.useQuery("get", "/api/sessions/{session_id}/shares", {
    params: { path: { session_id: sessionId } },
  });
}

export function useCreateShareLink(sessionId: string) {
  const mutation = $api.useMutation("post", "/api/sessions/{session_id}/share", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/shares"],
      });
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Failed to create share link";
      toast.error(message);
    },
  });

  return {
    createShareLink: (messageId: string, title?: string) =>
      mutation.mutateAsync({
        params: { path: { session_id: sessionId } },
        body: { message_id: messageId, title },
      }),
    isPending: mutation.isPending,
  };
}

export function useDeleteShareLink() {
  const mutation = $api.useMutation("delete", "/api/shared/{share_id}", {
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["get", "/api/sessions/{session_id}/shares"],
      });
      toast.success("Share link revoked");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Failed to revoke share link";
      toast.error(message);
    },
  });

  return {
    deleteShareLink: (shareId: string) =>
      mutation.mutate({ params: { path: { share_id: shareId } } }),
    isPending: mutation.isPending,
  };
}
