import Link from "next/link";

export default function SessionNotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center">
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-bold">404</h1>
        <h2 className="text-2xl font-semibold">Session Not Found</h2>
        <p className="text-muted-foreground">
          The session you are looking for does not exist or has been deleted.
        </p>
        <Link
          href="/"
          className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          Back to Projects
        </Link>
      </div>
    </div>
  );
}
