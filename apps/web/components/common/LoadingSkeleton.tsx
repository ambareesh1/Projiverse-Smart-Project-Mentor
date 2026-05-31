import { Skeleton } from "@/components/ui/skeleton";

export function PageHeaderSkeleton() {
  return (
    <div className="space-y-3">
      <Skeleton className="h-8 w-64" />
      <Skeleton className="h-4 w-96 max-w-full" />
    </div>
  );
}

export function ProjectCardSkeleton() {
  return (
    <div className="rounded-2xl border border-primary/10 bg-white/80 p-6 shadow-card">
      <div className="mb-4 flex items-start gap-3">
        <div className="size-11 shrink-0 rounded-2xl shimmer" />
        <div className="flex-1 space-y-2">
          <div className="h-5 w-2/3 rounded-lg shimmer" />
          <div className="h-3 w-1/3 rounded-lg shimmer" />
        </div>
      </div>
      <div className="mb-4 h-4 w-full rounded-lg shimmer" />
      <div className="flex gap-2">
        <div className="h-6 w-16 rounded-full shimmer" />
        <div className="h-6 w-20 rounded-full shimmer" />
      </div>
    </div>
  );
}

export function ExplanationSkeleton() {
  return (
    <div className="space-y-4 rounded-2xl border bg-white p-6 shadow-card">
      <Skeleton className="h-6 w-48" />
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-3/4" />
    </div>
  );
}

export function ChatSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="ml-auto h-16 w-3/4 rounded-2xl" />
      <Skeleton className="h-24 w-4/5 rounded-2xl" />
    </div>
  );
}

export function LearnPageSkeleton() {
  return (
    <div className="space-y-6 pb-10">
      <div className="rounded-2xl border bg-white p-6 shadow-card sm:p-8">
        <div className="space-y-4">
          <div className="flex gap-2">
            <Skeleton className="h-6 w-28 rounded-full" />
            <Skeleton className="h-6 w-24 rounded-full" />
          </div>
          <Skeleton className="h-9 w-2/3 max-w-md" />
          <Skeleton className="h-4 w-full max-w-2xl" />
          <Skeleton className="h-4 w-5/6 max-w-xl" />
          <div className="flex gap-2 pt-2">
            <Skeleton className="h-6 w-16 rounded-full" />
            <Skeleton className="h-6 w-20 rounded-full" />
            <Skeleton className="h-6 w-14 rounded-full" />
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[240px_minmax(0,1fr)] xl:grid-cols-[240px_minmax(0,1fr)_320px]">
        <div className="hidden space-y-2 rounded-2xl border bg-white p-4 lg:block">
          {Array.from({ length: 8 }).map((_, index) => (
            <Skeleton key={index} className="h-10 w-full rounded-xl" />
          ))}
        </div>
        <ExplanationSkeleton />
        <div className="hidden space-y-4 xl:block">
          <Skeleton className="h-48 w-full rounded-2xl" />
          <Skeleton className="h-32 w-full rounded-2xl" />
        </div>
      </div>
    </div>
  );
}
