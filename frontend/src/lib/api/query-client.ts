/**
 * TanStack Query client setup with openapi-react-query integration
 */
import { QueryClient } from "@tanstack/react-query";
import createClient from "openapi-react-query";
import { apiClient } from "./client";

/**
 * Global QueryClient instance with default configuration
 */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60 * 1000, // Data is fresh for 1 minute
      gcTime: 5 * 60 * 1000, // Cache persists for 5 minutes
      refetchOnWindowFocus: false, // Don't auto-refetch on window focus
      retry: 1, // Retry failed requests once
    },
    mutations: {
      retry: false, // Don't retry failed mutations
    },
  },
});

/**
 * Type-safe query/mutation hooks from OpenAPI schema
 * Usage:
 *   const { data } = $api.useQuery("get", "/api/projects");
 *   const mutation = $api.useMutation("post", "/api/projects");
 */
export const $api = createClient(apiClient, queryClient);
