"use client";

import { use, useState } from "react";
import { useRouter } from "next/navigation";
import { AppLayout } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ArrowLeft } from "lucide-react";
import { $api } from "@/lib/api/query-client";
import { ChatContainer } from "@/components/chat/chat-container";
import { FileManager } from "@/components/files";
import { ArtifactGallery } from "@/components/artifacts";
import { VersionManager } from "@/components/versions";

interface SessionPageProps {
  params: Promise<{
    projectId: string;
    sessionId: string;
  }>;
}

export default function SessionPage({ params }: SessionPageProps) {
  const router = useRouter();
  const { projectId, sessionId } = use(params);
  const [rightTab, setRightTab] = useState("files");

  const { data: session, isLoading } = $api.useQuery("get", "/api/sessions/{session_id}", {
    params: { path: { session_id: sessionId } },
  });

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
        <div className="flex flex-col h-full p-4">
          <Tabs value={rightTab} onValueChange={setRightTab} className="flex flex-col h-full">
            <TabsList className="grid w-full grid-cols-3 mb-4">
              <TabsTrigger value="files">Files</TabsTrigger>
              <TabsTrigger value="artifacts">Artifacts</TabsTrigger>
              <TabsTrigger value="versions">Versions</TabsTrigger>
            </TabsList>
            <TabsContent value="files" className="flex-1 min-h-0">
              <FileManager sessionId={sessionId} />
            </TabsContent>
            <TabsContent value="artifacts" className="flex-1 min-h-0">
              <ArtifactGallery sessionId={sessionId} />
            </TabsContent>
            <TabsContent value="versions" className="flex-1 min-h-0">
              <VersionManager sessionId={sessionId} />
            </TabsContent>
          </Tabs>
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
