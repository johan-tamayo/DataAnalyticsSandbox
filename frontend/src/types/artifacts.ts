/**
 * Shared artifact type definitions used across components, hooks, and stores
 */

export type ArtifactType =
  | "plot_png"
  | "plot_svg"
  | "plot_html"
  | "table_html"
  | "table_csv"
  | "text"
  | "json"
  | "other";

export interface Artifact {
  id: string;
  type: ArtifactType | (string & {});
  title: string;
  contentUrl: string;
  filename?: string;
  fileSize?: number;
  createdAt?: string;
  messageId?: string;
  executionId?: string;
}

export interface CodeExecution {
  id: string;
  code: string;
  status: "pending" | "running" | "success" | "failed";
  stdout: string;
  stderr: string;
  error?: string;
  execution_time_ms?: number;
  messageId?: string;
}
