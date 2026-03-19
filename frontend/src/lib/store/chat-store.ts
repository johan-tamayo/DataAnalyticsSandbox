/**
 * Zustand store for chat state management
 */
import { create } from "zustand";
import type { components } from "@/types/api";

type MessageResponse = components["schemas"]["MessageResponse"];

export interface CodeExecution {
  id: string;
  code: string;
  status: "pending" | "running" | "success" | "failed";
  stdout: string;
  stderr: string;
  error?: string;
  execution_time_ms?: number;
}

export interface Artifact {
  id: string;
  type: string;
  title: string;
  content_url: string;
}

interface ChatState {
  // WebSocket connection state
  isConnected: boolean;
  isConnecting: boolean;
  error: string | null;

  // Messages
  messages: MessageResponse[];
  streamingMessage: string;
  isStreaming: boolean;

  // Code executions
  codeExecutions: CodeExecution[];

  // Artifacts
  artifacts: Artifact[];

  // Actions
  setConnected: (connected: boolean) => void;
  setConnecting: (connecting: boolean) => void;
  setError: (error: string | null) => void;

  // Message actions
  setMessages: (messages: MessageResponse[]) => void;
  addMessage: (message: MessageResponse) => void;
  startStreaming: () => void;
  appendToStreamingMessage: (delta: string) => void;
  completeStreamingMessage: (messageId: string, content: string) => void;
  clearMessages: () => void;

  // Code execution actions
  addCodeExecution: (execution: CodeExecution) => void;
  updateExecutionStatus: (
    executionId: string,
    status: CodeExecution["status"],
    stdout?: string,
    stderr?: string,
    error?: string,
    executionTimeMs?: number
  ) => void;

  // Artifact actions
  addArtifact: (artifact: Artifact) => void;
  clearArtifacts: () => void;
}

export const useChatStore = create<ChatState>((set) => ({
  // Initial state
  isConnected: false,
  isConnecting: false,
  error: null,
  messages: [],
  streamingMessage: "",
  isStreaming: false,
  codeExecutions: [],
  artifacts: [],

  // Connection actions
  setConnected: (connected) => set({ isConnected: connected }),
  setConnecting: (connecting) => set({ isConnecting: connecting }),
  setError: (error) => set({ error }),

  // Message actions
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
        {
          role: "assistant" as const,
          content,
          id: messageId,
          session_id: state.messages[0]?.session_id || "",
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        },
      ],
    })),
  clearMessages: () => set({ messages: [], streamingMessage: "", isStreaming: false }),

  // Code execution actions
  addCodeExecution: (execution) =>
    set((state) => ({
      codeExecutions: [...state.codeExecutions, execution],
    })),
  updateExecutionStatus: (executionId, status, stdout, stderr, error, executionTimeMs) =>
    set((state) => ({
      codeExecutions: state.codeExecutions.map((exec) =>
        exec.id === executionId
          ? {
              ...exec,
              status,
              stdout: stdout ?? exec.stdout,
              stderr: stderr ?? exec.stderr,
              error: error ?? exec.error,
              execution_time_ms: executionTimeMs ?? exec.execution_time_ms,
            }
          : exec
      ),
    })),

  // Artifact actions
  addArtifact: (artifact) =>
    set((state) => ({
      artifacts: [...state.artifacts, artifact],
    })),
  clearArtifacts: () => set({ artifacts: [] }),
}));
