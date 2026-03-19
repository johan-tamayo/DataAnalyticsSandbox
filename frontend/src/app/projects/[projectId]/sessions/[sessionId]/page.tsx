import { notFound } from "next/navigation";

interface SessionPageProps {
  params: Promise<{
    projectId: string;
    sessionId: string;
  }>;
}

export default async function SessionPage({ params }: SessionPageProps) {
  const { projectId, sessionId } = await params;

  // Validate UUID format for both IDs
  const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  if (!uuidRegex.test(projectId) || !uuidRegex.test(sessionId)) {
    notFound();
  }

  return (
    <div className="flex h-screen flex-col">
      <header className="border-b">
        <div className="container flex h-16 items-center px-4">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <a href="/" className="hover:text-foreground">
              Projects
            </a>
            <span>/</span>
            <a href={`/projects/${projectId}`} className="hover:text-foreground">
              Project
            </a>
            <span>/</span>
            <span className="text-foreground">Session {sessionId.slice(0, 8)}</span>
          </div>
        </div>
      </header>
      <div className="flex flex-1 overflow-hidden">
        {/* Left Sidebar - Projects/Sessions */}
        <aside className="w-64 border-r bg-muted/40">
          <div className="p-4">
            <h3 className="font-semibold mb-2">Sessions</h3>
            <p className="text-sm text-muted-foreground">
              Session navigation will be implemented here
            </p>
          </div>
        </aside>

        {/* Main Chat Area */}
        <main className="flex flex-1 flex-col">
          <div className="flex-1 overflow-auto p-4">
            <div className="max-w-3xl mx-auto space-y-4">
              <p className="text-muted-foreground text-center py-12">
                Chat interface will be implemented here
              </p>
            </div>
          </div>
          <div className="border-t p-4">
            <div className="max-w-3xl mx-auto">
              <p className="text-sm text-muted-foreground text-center">
                Chat input will be implemented here
              </p>
            </div>
          </div>
        </main>

        {/* Right Panel - Files/Artifacts */}
        <aside className="w-80 border-l bg-muted/40">
          <div className="p-4">
            <h3 className="font-semibold mb-2">Files & Artifacts</h3>
            <p className="text-sm text-muted-foreground">
              File upload and artifacts will be implemented here
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
