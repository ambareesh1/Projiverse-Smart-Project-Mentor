import Link from "next/link";

import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center px-4 text-center">
      <p className="text-sm font-medium text-primary">404</p>
      <h1 className="mt-2 text-2xl font-bold">Project not found</h1>
      <p className="mt-2 max-w-md text-muted-foreground">
        This project may have been removed or the link is incorrect.
      </p>
      <Button asChild className="mt-6">
        <Link href="/projects">Back to projects</Link>
      </Button>
    </div>
  );
}
