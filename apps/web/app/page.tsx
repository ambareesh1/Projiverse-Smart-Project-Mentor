import Link from "next/link";
import { ArrowRight, BookOpen, MessageCircleQuestion, Sparkles, Upload } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { APP_NAME } from "@projiverse/shared";

const STEPS = [
  {
    title: "Upload your project",
    description: "ZIP or GitHub — same project you use in college.",
    icon: Upload,
  },
  {
    title: "AI analyzes your code",
    description: "Tech stack, structure, APIs, and diagrams — step by step.",
    icon: Sparkles,
  },
  {
    title: "Learn & ask questions",
    description: "Beginner explanations, viva prep, and industry notes.",
    icon: MessageCircleQuestion,
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <div className="flex items-center gap-2">
          <div className="flex size-9 items-center justify-center rounded-xl bg-primary text-primary-foreground">
            <BookOpen className="size-5" />
          </div>
          <span className="font-semibold">Projiverse</span>
        </div>
        <Button asChild variant="outline">
          <Link href="/dashboard">Go to dashboard</Link>
        </Button>
      </header>

      <main className="mx-auto max-w-6xl px-4 pb-20 pt-8 sm:px-6 sm:pt-16">
        <section className="cockpit-grid rounded-3xl border bg-white/80 p-8 shadow-card sm:p-12">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex rounded-full bg-highlight/20 px-3 py-1 text-xs font-medium text-highlight-foreground">
              AI learning cockpit for students
            </span>
            <h1 className="mt-4 text-4xl font-bold tracking-tight sm:text-5xl">
              {APP_NAME}
            </h1>
            <p className="mt-4 text-lg text-muted-foreground">
              Understand any academic project — from first upload to viva-ready
              explanations. No overwhelm, just clear guidance.
            </p>
            <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
              <Button asChild size="lg">
                <Link href="/projects/new">
                  Upload a project
                  <ArrowRight className="size-4" />
                </Link>
              </Button>
              <Button asChild size="lg" variant="outline">
                <Link href="/dashboard">View dashboard</Link>
              </Button>
            </div>
          </div>
        </section>

        <section className="mt-12 grid gap-4 md:grid-cols-3">
          {STEPS.map((step) => (
            <Card key={step.title} className="border-border/70 bg-white/90">
              <CardContent className="p-6">
                <div className="mb-4 flex size-11 items-center justify-center rounded-2xl bg-primary/10 text-primary">
                  <step.icon className="size-5" />
                </div>
                <h2 className="font-semibold">{step.title}</h2>
                <p className="mt-2 text-sm text-muted-foreground">{step.description}</p>
              </CardContent>
            </Card>
          ))}
        </section>
      </main>
    </div>
  );
}
