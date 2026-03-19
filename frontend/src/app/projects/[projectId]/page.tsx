"use client";

import { use, useState } from "react";
import { useRouter } from "next/navigation";
import { AppLayout } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { SessionCard, SessionFormDialog } from "@/components/projects";
import { useProject, useSessions, useSessionMutations } from "@/hooks";
import { Session } from "@/types/session";
import { Plus, MessageSquare, ArrowLeft } from "lucide-react";

interface ProjectPageProps {
  params: Promise<{
    projectId: string;
  }>;
}

export default function ProjectPage({ params }: ProjectPageProps) {
  const router = useRouter();
  const { projectId } = use(params);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editingSession, setEditingSession] = useState<Pick<
    Session,
    "id" | "name" | "description"
  > | null>(null);
  const [deletingSessionId, setDeletingSessionId] = useState<string | null>(null);

  const { data: project, isLoading: projectLoading, error: projectError } = useProject(projectId);
  const {
    data: sessions,
    isLoading: sessionsLoading,
    error: sessionsError,
  } = useSessions(projectId);
  const { createSession, updateSession, deleteSession, isCreating, isUpdating } =
    useSessionMutations();

  const handleCreateSession = (data: { name: string; description: string }) => {
    createSession({
      projectId,
      name: data.name,
      description: data.description || null,
      onSuccess: (sessionId) => {
        router.push(`/projects/${projectId}/sessions/${sessionId}`);
      },
    });
    setCreateDialogOpen(false);
  };

  const handleEditSession = (session: Pick<Session, "id" | "name" | "description">) => {
    setEditingSession(session);
  };

  const handleUpdateSession = (data: { name: string; description: string }) => {
    if (editingSession) {
      updateSession({
        sessionId: editingSession.id,
        name: data.name,
        description: data.description || null,
      });
      setEditingSession(null);
    }
  };

  const handleDeleteSession = (sessionId: string) => {
    setDeletingSessionId(sessionId);
  };

  const confirmDeleteSession = () => {
    if (deletingSessionId) {
      deleteSession(deletingSessionId);
    }
  };

  const isLoading = projectLoading || sessionsLoading;
  const error = projectError || sessionsError;

  return (
    <AppLayout
      headerTitle={projectLoading ? "Loading..." : project?.name || "Project"}
      headerDescription={project?.description || undefined}
      headerActions={
        <>
          <Button variant="outline" onClick={() => router.push("/")}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back to Projects
          </Button>
          <Button onClick={() => setCreateDialogOpen(true)}>
            <Plus className="h-4 w-4 mr-2" />
            New Session
          </Button>
        </>
      }
      breadcrumbItems={[
        { label: "Projects", href: "/" },
        { label: project?.name || "Loading...", href: `/projects/${projectId}` },
      ]}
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
              Failed to load data: {error.message || "Unknown error"}
            </p>
            <Button onClick={() => window.location.reload()} variant="outline" className="mt-4">
              Retry
            </Button>
          </div>
        )}

        {/* Empty State */}
        {!isLoading && !error && sessions && sessions.length === 0 && (
          <div className="text-center py-12">
            <MessageSquare className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
            <h3 className="text-lg font-semibold mb-2">No sessions yet</h3>
            <p className="text-muted-foreground mb-4">
              Create your first session to start analyzing data.
            </p>
            <Button onClick={() => setCreateDialogOpen(true)}>
              <Plus className="h-4 w-4 mr-2" />
              Create Session
            </Button>
          </div>
        )}

        {/* Sessions Grid */}
        {!isLoading && !error && sessions && sessions.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {sessions.map((session) => (
              <SessionCard
                key={session.id}
                session={session}
                projectId={projectId}
                onEdit={handleEditSession}
                onDelete={handleDeleteSession}
              />
            ))}
          </div>
        )}
      </div>

      {/* Create Session Dialog */}
      <SessionFormDialog
        open={createDialogOpen}
        onOpenChange={setCreateDialogOpen}
        mode="create"
        onSubmit={handleCreateSession}
        isSubmitting={isCreating}
      />

      {/* Edit Session Dialog */}
      <SessionFormDialog
        open={editingSession !== null}
        onOpenChange={(open) => !open && setEditingSession(null)}
        mode="edit"
        initialData={{
          name: editingSession?.name || "",
          description: editingSession?.description || "",
        }}
        onSubmit={handleUpdateSession}
        isSubmitting={isUpdating}
      />

      {/* Delete Session Confirmation */}
      <ConfirmDialog
        open={deletingSessionId !== null}
        onOpenChange={(open) => !open && setDeletingSessionId(null)}
        title="Delete Session"
        description="Are you sure you want to delete this session? This will permanently delete all associated messages, files, and artifacts. This action cannot be undone."
        confirmLabel="Delete Session"
        onConfirm={confirmDeleteSession}
        variant="destructive"
      />
    </AppLayout>
  );
}
