"use client";

import { useMemo } from "react";
import type { Artifact, CodeExecution } from "@/types/artifacts";
import type { components } from "@/types/api";

type MessageResponse = components["schemas"]["MessageResponse"];

interface GroupedMessages {
  executionsByMessage: Map<string, CodeExecution[]>;
  artifactsByMessage: Map<string, Artifact[]>;
  unlinkedExecutions: CodeExecution[];
  unlinkedArtifacts: Artifact[];
  streamingMessageObj: MessageResponse | null;
}

export function useGroupedMessages(
  messages: MessageResponse[],
  codeExecutions: CodeExecution[],
  artifacts: Artifact[],
  streamingMessage: string | undefined,
  isStreaming: boolean | undefined
): GroupedMessages {
  const streamingMessageObj = useMemo<MessageResponse | null>(() => {
    if (!isStreaming) return null;
    return {
      role: "assistant",
      content: streamingMessage || "",
      id: "streaming",
      session_id: messages[0]?.session_id || "",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    // Only re-create when streaming state or content changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isStreaming, streamingMessage]);

  const { executionsByMessage, artifactsByMessage, unlinkedExecutions, unlinkedArtifacts } =
    useMemo(() => {
      const messageIds = new Set(messages.map((m) => m.id));
      const execMap = new Map<string, CodeExecution[]>();
      const artMap = new Map<string, Artifact[]>();
      const unlinkedExecs: CodeExecution[] = [];
      const unlinkedArts: Artifact[] = [];

      for (const exec of codeExecutions) {
        if (exec.messageId && messageIds.has(exec.messageId)) {
          const list = execMap.get(exec.messageId) || [];
          list.push(exec);
          execMap.set(exec.messageId, list);
        } else {
          unlinkedExecs.push(exec);
        }
      }

      for (const artifact of artifacts) {
        if (artifact.messageId && messageIds.has(artifact.messageId)) {
          const list = artMap.get(artifact.messageId) || [];
          list.push(artifact);
          artMap.set(artifact.messageId, list);
        } else {
          unlinkedArts.push(artifact);
        }
      }

      return {
        executionsByMessage: execMap,
        artifactsByMessage: artMap,
        unlinkedExecutions: unlinkedExecs,
        unlinkedArtifacts: unlinkedArts,
      };
    }, [messages, codeExecutions, artifacts]);

  return {
    executionsByMessage,
    artifactsByMessage,
    unlinkedExecutions,
    unlinkedArtifacts,
    streamingMessageObj,
  };
}
