/**
 * File-related types
 * Re-exports and extensions of API schema types
 */

import { components } from "./api";

// Re-export API schema types for files
export type UploadedFile = components["schemas"]["FileResponse"];
