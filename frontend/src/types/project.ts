/**
 * Project-related types
 * Re-exports and extensions of API schema types
 */

import { components } from "./api";

// Re-export API schema types for projects
export type Project = components["schemas"]["ProjectResponse"];
export type ProjectCreate = components["schemas"]["ProjectCreate"];
export type ProjectUpdate = components["schemas"]["ProjectUpdate"];

// Mutation input types with callbacks
export interface CreateProjectInput extends ProjectCreate {
  onSuccess?: (projectId: string) => void;
}

export interface UpdateProjectInput {
  projectId: string;
  name: string;
  description: string | null;
}
