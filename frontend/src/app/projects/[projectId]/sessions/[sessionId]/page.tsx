import { notFound } from "next/navigation";
import { AppLayout } from "@/components/layout";
import type { BreadcrumbItem } from "@/components/layout";

interface SessionPageProps {
  params: Promise<{
    projectId: string;
    sessionId: string;
  }>;
}

export default async function SessionPage({ params }: SessionPageProps) {
  const { projectId, sessionId } = await params;

  // Validate UUID formats
  const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  if (!uuidRegex.test(projectId) || !uuidRegex.test(sessionId)) {
    notFound();
  }

  const breadcrumbItems: BreadcrumbItem[] = [
    { label: "Projects", href: "/" },
    { label: "Project", href: `/projects/${projectId}` },
    { label: "Session", current: true },
  ];

  const rightPanel = (
    <div className="flex flex-col h-full">
      <div className="border-b p-4">
        <h3 className="font-semibold">Files & Artifacts</h3>
      </div>
      <div className="flex-1 p-4">
        <p className="text-sm text-muted-foreground">
          File upload and artifact display will be implemented here
        </p>
      </div>
    </div>
  );

  return (
    <AppLayout
      headerTitle="Chat Session"
      headerDescription="Interact with your data analysis assistant"
      breadcrumbItems={breadcrumbItems}
      rightPanel={rightPanel}
      rightPanelWidth="lg"
    >
      <div className="flex flex-col h-full">
        <div className="flex-1 overflow-y-auto p-6">
          <div className="max-w-3xl mx-auto">
            <div className="text-center py-12">
              <p className="text-muted-foreground">Chat interface will be implemented here</p>
              <p className="text-sm text-muted-foreground mt-2">Session ID: {sessionId}</p>
            </div>
          </div>
        </div>

        <div className="border-t p-4">
          <div className="max-w-3xl mx-auto">
            <p className="text-sm text-muted-foreground text-center">
              Chat input will be implemented here
            </p>
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
