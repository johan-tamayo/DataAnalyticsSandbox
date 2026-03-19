import { AppLayout } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";

export default function HomePage() {
  return (
    <AppLayout
      headerTitle="Projects"
      headerDescription="Manage your data analysis projects"
      headerActions={
        <Button>
          <Plus className="h-4 w-4 mr-2" />
          New Project
        </Button>
      }
    >
      <div className="container px-6 py-8">
        <div className="text-center py-12">
          <p className="text-muted-foreground">Project list will be implemented here</p>
        </div>
      </div>
    </AppLayout>
  );
}
