"use client";

import { useMemo } from "react";
import { useSessionArtifacts } from "./use-artifacts";
import { useChatStore } from "@/lib/store/chat-store";
import type { Artifact } from "@/types/artifacts";
import type { components } from "@/types/api";

type ArtifactResponse = components["schemas"]["ArtifactResponse"];

function apiToArtifact(a: ArtifactResponse): Artifact {
  return {
    id: a.id,
    type: a.artifact_type,
    title: a.filename,
    contentUrl: a.blob_url,
    filename: a.filename,
    fileSize: a.file_size,
    createdAt: a.created_at,
  };
}

/**
 * Merges API-persisted artifacts with live WebSocket artifacts,
 * deduplicating by id. Returns a unified Artifact[] list.
 */
export function useMergedArtifacts(sessionId: string) {
  const { data: apiArtifacts, isLoading } = useSessionArtifacts(sessionId);
  const wsArtifacts = useChatStore((s) => s.artifacts);

  const artifacts = useMemo(() => {
    const apiMapped = (apiArtifacts ?? []).map(apiToArtifact);
    const apiIds = new Set(apiMapped.map((a) => a.id));
    const wsOnly = wsArtifacts
      .filter((a) => !apiIds.has(a.id))
      .map(
        (a): Artifact => ({
          id: a.id,
          type: a.type,
          title: a.title,
          contentUrl: a.contentUrl,
        })
      );
    return [...apiMapped, ...wsOnly];
  }, [apiArtifacts, wsArtifacts]);

  return { artifacts, isLoading };
}
