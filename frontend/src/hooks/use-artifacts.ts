import { $api } from "@/lib/api/query-client";

export function useSessionArtifacts(sessionId: string) {
  return $api.useQuery("get", "/api/sessions/{session_id}/artifacts", {
    params: {
      path: { session_id: sessionId },
      query: { limit: 100, offset: 0 },
    },
  });
}
