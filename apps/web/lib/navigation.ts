import {
  BookOpen,
  Brain,
  FolderKanban,
  GraduationCap,
  LayoutDashboard,
  Loader2,
  MessageCircleQuestion,
  Rocket,
  Sparkles,
} from "lucide-react";

export const PROJECT_NAV_ITEMS = [
  {
    href: (id: string) => `/projects/${id}`,
    label: "Overview",
    icon: Sparkles,
  },
  {
    href: (id: string) => `/projects/${id}/learn`,
    label: "Learn",
    icon: BookOpen,
  },
  {
    href: (id: string) => `/projects/${id}/viva`,
    label: "Viva Prep",
    icon: GraduationCap,
  },
  {
    href: (id: string) => `/projects/${id}/industry-upgrade`,
    label: "Industry Upgrade",
    icon: Rocket,
  },
  {
    href: (id: string) => `/projects/${id}/ask`,
    label: "Ask AI",
    icon: MessageCircleQuestion,
  },
  {
    href: (id: string) => `/projects/${id}/processing`,
    label: "Processing",
    icon: Loader2,
  },
] as const;

export const MAIN_NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/projects/new", label: "New Project", icon: Brain },
] as const;
