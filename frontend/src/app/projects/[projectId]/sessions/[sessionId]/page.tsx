"use client";

import { use } from "react";
import { useRouter } from "next/navigation";
import { AppLayout } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { ArrowLeft } from "lucide-react";
import { $api } from "@/lib/api/query-client";
import { ChatContainer } from "@/components/chat/chat-container";
import { FileManager } from "@/components/files";
import { ArtifactGallery } from "@/components/artifacts";

interface SessionPageProps {
  params: Promise<{
    projectId: string;
    sessionId: string;
  }>;
}

export default function SessionPage({ params }: SessionPageProps) {
  const router = useRouter();
  const { projectId, sessionId } = use(params);

  // Fetch session details
  const { data: session, isLoading } = $api.useQuery("get", "/api/sessions/{session_id}", {
    params: { path: { session_id: sessionId } },
  });

  // Fetch project details for breadcrumb
  const { data: project } = $api.useQuery("get", "/api/projects/{project_id}", {
    params: { path: { project_id: projectId } },
  });

  return (
    <AppLayout
      headerTitle={isLoading ? "Loading..." : session?.name || "Session"}
      headerDescription={session?.description || undefined}
      headerActions={
        <Button variant="outline" onClick={() => router.push(`/projects/${projectId}`)}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Project
        </Button>
      }
      breadcrumbItems={[
        { label: "Projects", href: "/" },
        { label: project?.name || "Project", href: `/projects/${projectId}` },
        {
          label: session?.name || "Session",
          href: `/projects/${projectId}/sessions/${sessionId}`,
        },
      ]}
      rightPanel={
        <div className="flex flex-col gap-4 p-4">
          <FileManager sessionId={sessionId} />
          <ArtifactGallery sessionId={sessionId} />
        </div>
      }
      rightPanelWidth="lg"
    >
      <div className="h-full">
        <ChatContainer sessionId={sessionId} />
      </div>
    </AppLayout>
  );
}
