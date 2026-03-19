export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b">
        <div className="container flex h-16 items-center px-4">
          <h1 className="text-xl font-semibold">AIDO Experiment Sandbox</h1>
        </div>
      </header>
      <main className="flex-1 container px-4 py-8">
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h2 className="text-3xl font-bold tracking-tight">Projects</h2>
            <p className="text-muted-foreground">Manage your data analysis projects</p>
          </div>
        </div>
        <div className="text-center py-12">
          <p className="text-muted-foreground">Project list will be implemented here</p>
        </div>
      </main>
    </div>
  );
}
