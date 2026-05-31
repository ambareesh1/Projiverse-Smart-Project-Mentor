import type { LucideIcon } from "lucide-react";
import {
  Briefcase,
  GraduationCap,
  Lightbulb,
  MapPin,
  Sparkles,
} from "lucide-react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const calloutVariants = cva(
  "rounded-2xl border px-4 py-4 sm:px-5 sm:py-4",
  {
    variants: {
      variant: {
        simple:
          "border-primary/15 bg-gradient-to-br from-primary/[0.06] via-white to-white",
        viva: "border-highlight/30 bg-gradient-to-br from-highlight/10 via-white to-white",
        industry:
          "border-violet-200/80 bg-gradient-to-br from-violet-50/80 via-white to-white",
        usage:
          "border-emerald-200/70 bg-gradient-to-br from-emerald-50/60 via-white to-white",
        tip: "border-border/80 bg-muted/30",
        info: "border-primary/20 bg-primary/[0.04]",
      },
    },
    defaultVariants: {
      variant: "simple",
    },
  },
);

const CALLOUT_META: Record<
  NonNullable<VariantProps<typeof calloutVariants>["variant"]>,
  { label: string; icon: LucideIcon; iconClass: string }
> = {
  simple: { label: "Simple explanation", icon: Sparkles, iconClass: "text-primary" },
  viva: { label: "Viva tip", icon: GraduationCap, iconClass: "text-amber-700" },
  industry: { label: "Industry note", icon: Briefcase, iconClass: "text-violet-700" },
  usage: {
    label: "Where this is used in your project",
    icon: MapPin,
    iconClass: "text-emerald-700",
  },
  tip: { label: "Helpful tip", icon: Lightbulb, iconClass: "text-primary" },
  info: { label: "Note", icon: Lightbulb, iconClass: "text-primary" },
};

export interface CalloutProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof calloutVariants> {
  title?: string;
  icon?: LucideIcon;
}

export function Callout({
  className,
  variant = "simple",
  title,
  icon,
  children,
  ...props
}: CalloutProps) {
  const meta = CALLOUT_META[variant ?? "simple"];
  const Icon = icon ?? meta.icon;

  return (
    <div className={cn(calloutVariants({ variant }), className)} {...props}>
      <div className="flex gap-3">
        <div
          className={cn(
            "flex size-9 shrink-0 items-center justify-center rounded-xl bg-white/80 shadow-sm",
            meta.iconClass,
          )}
        >
          <Icon className="size-4" />
        </div>
        <div className="min-w-0 flex-1 space-y-1.5">
          <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            {title ?? meta.label}
          </p>
          <div className="text-sm leading-7 text-foreground [&_ul]:mt-2 [&_ul]:list-disc [&_ul]:space-y-1 [&_ul]:pl-4">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
}
