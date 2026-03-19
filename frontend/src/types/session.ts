/**
 * Session-related types
 * Re-exports and extensions of API schema types
 */

import { components } from "./api";

// Re-export API schema types for sessions
export type Session = components["schemas"]["SessionDetailResponse"];
export type SessionCreate = components["schemas"]["SessionCreate"];
export type SessionUpdate = components["schemas"]["SessionUpdate"];

export interface RecentSession {
  id: string;
  project_id: string;
  name: string;
  description?: string | null;
  created_at: string;
  updated_at: string;
  project_name: string;
}

// Mutation input types with callbacks
export interface CreateSessionInput extends SessionCreate {
  projectId: string;
  onSuccess?: (sessionId: string) => void;
}

export interface UpdateSessionInput {
  sessionId: string;
  name: string;
  description: string | null;
}
