/**
 * Zustand store for chat state management
 */
import { create } from "zustand";
import type { components } from "@/types/api";
import type { Artifact, CodeExecution } from "@/types/artifacts";

type MessageResponse = components["schemas"]["MessageResponse"];

export type { Artifact, CodeExecution };

interface ExecutionStatusUpdate {
  status: CodeExecution["status"];
  stdout?: string;
  stderr?: string;
  error?: string;
  executionTimeMs?: number;
}

interface ChatState {
  isConnected: boolean;
  isConnecting: boolean;
  error: string | null;

  messages: MessageResponse[];
  streamingMessage: string;
  isStreaming: boolean;

  codeExecutions: CodeExecution[];
  artifacts: Artifact[];

  setConnected: (connected: boolean) => void;
  setConnecting: (connecting: boolean) => void;
  setError: (error: string | null) => void;

  setMessages: (messages: MessageResponse[]) => void;
  addMessage: (message: MessageResponse) => void;
  startStreaming: () => void;
  appendToStreamingMessage: (delta: string) => void;
  completeStreamingMessage: (messageId: string, content: string) => void;
  clearMessages: () => void;

  addCodeExecution: (execution: CodeExecution) => void;
  updateExecutionStatus: (executionId: string, update: ExecutionStatusUpdate) => void;
  setCodeExecutions: (executions: CodeExecution[]) => void;

  addArtifact: (artifact: Artifact) => void;
  setArtifacts: (artifacts: Artifact[]) => void;
  clearArtifacts: () => void;
  clearCodeExecutions: () => void;
}

export function createLocalMessage(
  role: "user" | "assistant",
  content: string,
  sessionId: string,
  id?: string
): MessageResponse {
  const now = new Date().toISOString();
  return {
    role,
    content,
    id: id ?? crypto.randomUUID(),
    session_id: sessionId,
    created_at: now,
    updated_at: now,
  };
}

export const useChatStore = create<ChatState>((set) => ({
  isConnected: false,
  isConnecting: false,
  error: null,
  messages: [],
  streamingMessage: "",
  isStreaming: false,
  codeExecutions: [],
  artifacts: [],

  setConnected: (connected) => set({ isConnected: connected }),
  setConnecting: (connecting) => set({ isConnecting: connecting }),
  setError: (error) => set({ error }),

  setMessages: (messages) => set({ messages }),
  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message],
    })),
  startStreaming: () =>
    set({
      isStreaming: true,
      streamingMessage: "",
    }),
  appendToStreamingMessage: (delta) =>
    set((state) => ({
      streamingMessage: state.streamingMessage + delta,
    })),
  completeStreamingMessage: (messageId, content) =>
    set((state) => ({
      isStreaming: false,
      streamingMessage: "",
      messages: [
        ...state.messages,
        createLocalMessage("assistant", content, state.messages[0]?.session_id || "", messageId),
      ],
    })),
  clearMessages: () => set({ messages: [], streamingMessage: "", isStreaming: false }),

  addCodeExecution: (execution) =>
    set((state) => ({
      codeExecutions: [...state.codeExecutions, execution],
    })),
  updateExecutionStatus: (executionId, update) =>
    set((state) => ({
      codeExecutions: state.codeExecutions.map((exec) =>
        exec.id === executionId
          ? {
              ...exec,
              status: update.status,
              stdout: update.stdout ?? exec.stdout,
              stderr: update.stderr ?? exec.stderr,
              error: update.error ?? exec.error,
              execution_time_ms: update.executionTimeMs ?? exec.execution_time_ms,
            }
          : exec
      ),
    })),

  setCodeExecutions: (executions) => set({ codeExecutions: executions }),

  addArtifact: (artifact) =>
    set((state) => ({
      artifacts: [...state.artifacts, artifact],
    })),
  setArtifacts: (artifacts) => set({ artifacts }),
  clearArtifacts: () => set({ artifacts: [] }),
  clearCodeExecutions: () => set({ codeExecutions: [] }),
}));
