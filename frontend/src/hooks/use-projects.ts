/**
 * Custom hooks for project API operations
 */
import { $api, queryClient } from "@/lib/api/query-client";
import { toast } from "sonner";
import { Project, CreateProjectInput, UpdateProjectInput } from "@/types/project";
import { QueryResult } from "@/types/common";

export function useProjects(): QueryResult<Project[]> {
  const { data, isLoading, error } = $api.useQuery("get", "/api/projects") as QueryResult<
    Project[]
  >;

  return { data, isLoading, error };
}

export function useProject(projectId: string): QueryResult<Project> {
  const { data, isLoading, error } = $api.useQuery("get", "/api/projects/{project_id}", {
    params: { path: { project_id: projectId } },
  }) as QueryResult<Project>;

  return { data, isLoading, error };
}

export function useProjectMutations() {
  const createProjectMutation = $api.useMutation("post", "/api/projects", {
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["get", "/api/projects"] });
      toast.success("Project created successfully");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to create project: " + message);
    },
  });

  const updateProjectMutation = $api.useMutation("put", "/api/projects/{project_id}", {
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["get", "/api/projects"] });
      toast.success("Project updated successfully");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to update project: " + message);
    },
  });

  const deleteProjectMutation = $api.useMutation("delete", "/api/projects/{project_id}", {
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["get", "/api/projects"] });
      toast.success("Project deleted successfully");
    },
    onError: (error: unknown) => {
      const message = error instanceof Error ? error.message : "Unknown error";
      toast.error("Failed to delete project: " + message);
    },
  });

  return {
    createProject: (data: CreateProjectInput) => {
      createProjectMutation.mutate(
        {
          body: {
            name: data.name,
            description: data.description,
          },
        },
        {
          onSuccess: (response) => {
            if (data.onSuccess && response.id) {
              data.onSuccess(response.id);
            }
          },
        }
      );
    },
    updateProject: (data: UpdateProjectInput) =>
      updateProjectMutation.mutate({
        params: { path: { project_id: data.projectId } },
        body: {
          name: data.name,
          description: data.description,
        },
      }),
    deleteProject: (projectId: string) =>
      deleteProjectMutation.mutate({
        params: { path: { project_id: projectId } },
      }),
    isCreating: createProjectMutation.isPending,
    isUpdating: updateProjectMutation.isPending,
    isDeleting: deleteProjectMutation.isPending,
  };
}
