import { notFound } from "next/navigation";

interface ProjectPageProps {
  params: Promise<{
    projectId: string;
  }>;
}

export default async function ProjectPage({ params }: ProjectPageProps) {
  const { projectId } = await params;

  // Validate projectId format (UUID)
  const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  if (!uuidRegex.test(projectId)) {
    notFound();
  }

  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b">
        <div className="container flex h-16 items-center px-4">
          <h1 className="text-xl font-semibold">AIDO Experiment Sandbox</h1>
        </div>
      </header>
      <main className="flex-1 container px-4 py-8">
        <div className="mb-8">
          <h2 className="text-3xl font-bold tracking-tight">Project Details</h2>
          <p className="text-muted-foreground">Project ID: {projectId}</p>
        </div>
        <div className="text-center py-12">
          <p className="text-muted-foreground">Session list will be implemented here</p>
        </div>
      </main>
    </div>
  );
}
