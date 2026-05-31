import { TopNavbar } from "@/components/layout/TopNavbar";
import { cn } from "@/lib/utils";

interface AppShellProps {
  children: React.ReactNode;
  sidebar?: React.ReactNode;
  rightPanel?: React.ReactNode;
  className?: string;
}

export function AppShell({
  children,
  sidebar,
  rightPanel,
  className,
}: AppShellProps) {
  return (
    <div className="min-h-screen">
      <TopNavbar />
      <div className="mx-auto flex max-w-[1600px] gap-0 lg:gap-6">
        {sidebar ? (
          <aside className="hidden w-64 shrink-0 lg:block lg:pl-6 lg:pt-6">
            <div className="glass-panel sticky top-24 p-4">{sidebar}</div>
          </aside>
        ) : null}
        <main
          className={cn(
            "min-w-0 flex-1 px-4 py-6 sm:px-6 lg:py-8",
            rightPanel ? "lg:pr-0" : "lg:pr-6",
            className,
          )}
        >
          {children}
        </main>
        {rightPanel ? (
          <aside className="hidden w-80 shrink-0 xl:block xl:pr-6 xl:pt-6">
            <div className="sticky top-24 space-y-4">{rightPanel}</div>
          </aside>
        ) : null}
      </div>
    </div>
  );
}
