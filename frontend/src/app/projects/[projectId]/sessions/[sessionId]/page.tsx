"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { AppLayout } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { ArrowLeft } from "lucide-react";
import { $api } from "@/lib/api/query-client";

interface SessionPageProps {
  params: Promise<{
    projectId: string;
    sessionId: string;
  }>;
}

export default function SessionPage({ params }: SessionPageProps) {
  const router = useRouter();
  const { projectId, sessionId } = React.use(params);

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
    >
      <div className="container px-6 py-8">
        <div className="text-center py-12">
          <h3 className="text-lg font-semibold mb-2">Chat interface coming soon</h3>
          <p className="text-muted-foreground">
            The full chat interface with file upload, code execution, and artifact visualization
            will be implemented here.
          </p>
        </div>
      </div>
    </AppLayout>
  );
}
