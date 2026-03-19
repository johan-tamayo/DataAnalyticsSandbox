"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { AppLayout } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { ProjectCard, ProjectFormDialog } from "@/components/projects";
import { useProjects, useProjectMutations } from "@/hooks";
import { Plus, FolderOpen } from "lucide-react";

export default function HomePage() {
  const router = useRouter();
  const [createDialogOpen, setCreateDialogOpen] = React.useState(false);
  const [editingProject, setEditingProject] = React.useState<{
    id: string;
    name: string;
    description: string;
  } | null>(null);
  const [deletingProjectId, setDeletingProjectId] = React.useState<string | null>(null);

  const { data: projects, isLoading, error } = useProjects();
  const { createProject, updateProject, deleteProject, isCreating, isUpdating } =
    useProjectMutations();

  const handleCreateProject = (data: { name: string; description: string }) => {
    createProject({
      name: data.name,
      description: data.description || null,
      onSuccess: (projectId) => {
        router.push(`/projects/${projectId}`);
      },
    });
    setCreateDialogOpen(false);
  };

  const handleUpdateProject = (data: { name: string; description: string }) => {
    if (!editingProject) return;
    updateProject({
      projectId: editingProject.id,
      name: data.name,
      description: data.description || null,
    });
    setEditingProject(null);
  };

  const handleDeleteProject = (projectId: string) => {
    setDeletingProjectId(projectId);
  };

  const confirmDeleteProject = () => {
    if (deletingProjectId) {
      deleteProject(deletingProjectId);
    }
  };

  const openEditDialog = (project: { id: string; name: string; description?: string | null }) => {
    setEditingProject({
      id: project.id,
      name: project.name,
      description: project.description || "",
    });
  };

  return (
    <AppLayout
      headerTitle="Projects"
      headerDescription="Manage your data analysis projects"
      headerActions={
        <Button onClick={() => setCreateDialogOpen(true)}>
          <Plus className="h-4 w-4 mr-2" />
          New Project
        </Button>
      }
    >
      <div className="container px-6 py-8">
        {/* Loading State */}
        {isLoading && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map((i) => (
              <Card key={i}>
                <CardHeader>
                  <Skeleton className="h-6 w-3/4" />
                  <Skeleton className="h-4 w-full mt-2" />
                </CardHeader>
                <CardContent>
                  <Skeleton className="h-4 w-1/2" />
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Error State */}
        {error && (
          <div className="text-center py-12">
            <p className="text-destructive">
              Failed to load projects: {error.message || "Unknown error"}
            </p>
            <Button onClick={() => window.location.reload()} variant="outline" className="mt-4">
              Retry
            </Button>
          </div>
        )}

        {/* Empty State */}
        {!isLoading && !error && projects && projects.length === 0 && (
          <div className="text-center py-12">
            <FolderOpen className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
            <h3 className="text-lg font-semibold mb-2">No projects yet</h3>
            <p className="text-muted-foreground mb-4">
              Create your first project to get started with data analysis.
            </p>
            <Button onClick={() => setCreateDialogOpen(true)}>
              <Plus className="h-4 w-4 mr-2" />
              Create Project
            </Button>
          </div>
        )}

        {/* Projects Grid */}
        {!isLoading && !error && projects && projects.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {projects.map((project) => (
              <ProjectCard
                key={project.id}
                project={project}
                onEdit={openEditDialog}
                onDelete={handleDeleteProject}
              />
            ))}
          </div>
        )}
      </div>

      {/* Create Project Dialog */}
      <ProjectFormDialog
        open={createDialogOpen}
        onOpenChange={setCreateDialogOpen}
        mode="create"
        onSubmit={handleCreateProject}
        isSubmitting={isCreating}
      />

      {/* Edit Project Dialog */}
      <ProjectFormDialog
        open={editingProject !== null}
        onOpenChange={(open) => !open && setEditingProject(null)}
        mode="edit"
        initialData={
          editingProject
            ? { name: editingProject.name, description: editingProject.description }
            : undefined
        }
        onSubmit={handleUpdateProject}
        isSubmitting={isUpdating}
      />

      {/* Delete Project Confirmation */}
      <ConfirmDialog
        open={deletingProjectId !== null}
        onOpenChange={(open) => !open && setDeletingProjectId(null)}
        title="Delete Project"
        description="Are you sure you want to delete this project? This will permanently delete the project and all its associated sessions, files, and data. This action cannot be undone."
        confirmLabel="Delete Project"
        onConfirm={confirmDeleteProject}
        variant="destructive"
      />
    </AppLayout>
  );
}
