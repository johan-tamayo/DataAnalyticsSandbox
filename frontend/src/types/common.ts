/**
 * Common/shared types used across the application
 */

// Generic query result type
export interface QueryResult<T> {
  data: T | undefined;
  isLoading: boolean;
  error: Error | null;
}
