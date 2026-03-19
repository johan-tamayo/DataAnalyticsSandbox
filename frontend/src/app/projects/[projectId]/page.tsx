import { notFound } from "next/navigation";
import { AppLayout } from "@/components/layout";
import type { BreadcrumbItem } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";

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

  const breadcrumbItems: BreadcrumbItem[] = [
    { label: "Projects", href: "/" },
    { label: "Project Details", current: true },
  ];

  return (
    <AppLayout
      headerTitle="Project Details"
      headerDescription={`Project ID: ${projectId}`}
      breadcrumbItems={breadcrumbItems}
      headerActions={
        <Button>
          <Plus className="h-4 w-4 mr-2" />
          New Session
        </Button>
      }
    >
      <div className="container px-6 py-8">
        <div className="text-center py-12">
          <p className="text-muted-foreground">Session list will be implemented here</p>
        </div>
      </div>
    </AppLayout>
  );
}
