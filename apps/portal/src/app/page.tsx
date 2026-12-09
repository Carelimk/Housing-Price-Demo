import Link from "next/link";
import { ArrowRight, BarChart3, Calculator, Database, Filter, History, Scale } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export default function HomePage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-20">
      <section className="mx-auto max-w-3xl text-center">
        <Badge variant="outline" className="mb-5">
          Task 2 · Unified property portal
        </Badge>
        <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
          Understand a property before you value it.
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-base text-muted-foreground sm:text-lg">
          Estimate a house from seven property features, review the shared history, and
          compare two candidates side by side. The same portal is ready for the market
          analysis application.
        </p>
        <div className="mt-7 flex flex-wrap justify-center gap-3">
          <Button asChild size="lg">
            <Link href="/estimator">
              <Calculator className="h-4 w-4" />
              Open estimator
              <ArrowRight className="h-4 w-4" />
            </Link>
          </Button>
          <Button asChild variant="outline" size="lg">
            <Link href="/market">
              <BarChart3 className="h-4 w-4" />
              Market analysis
            </Link>
          </Button>
        </div>
      </section>

      <section className="mt-14 grid gap-5 lg:grid-cols-2" aria-label="Applications">
        <Card className="border-primary/20">
          <CardHeader>
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
              <Calculator className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>Property Value Estimator</CardTitle>
            <CardDescription>
              App 1 · Python FastAPI backend + Task 1 ML service
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-muted-foreground">
              Enter all seven features, get a model-backed estimate, inspect the
              contribution chart, and keep a shared record of your estimates.
            </p>
            <ul className="grid gap-2 text-sm text-muted-foreground sm:grid-cols-2">
              <li className="flex items-center gap-2">
                <History className="h-4 w-4 text-primary" />
                Global history
              </li>
              <li className="flex items-center gap-2">
                <Scale className="h-4 w-4 text-primary" />
                Two-property comparison
              </li>
            </ul>
            <Button asChild variant="secondary">
              <Link href="/estimator">
                Start an estimate
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-accent text-accent-foreground">
              <BarChart3 className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>Property Market Analysis</CardTitle>
            <CardDescription>App 2 · Java Spring Boot backend + Caffeine</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-muted-foreground">
              Filter the 50-property dataset, inspect price segments, sort the table,
              run a what-if scenario against a selected baseline, and export CSV/PDF.
            </p>
            <ul className="grid gap-2 text-sm text-muted-foreground sm:grid-cols-2">
              <li className="flex items-center gap-2">
                <Filter className="h-4 w-4 text-primary" />
                Segment filters
              </li>
              <li className="flex items-center gap-2">
                <Database className="h-4 w-4 text-primary" />
                Read-only analytics
              </li>
            </ul>
            <Button asChild variant="outline">
              <Link href="/market">
                Open market dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </CardContent>
        </Card>
      </section>

      <section className="mt-10 rounded-xl border bg-card p-5 text-sm text-muted-foreground">
        <p>
          <strong className="text-foreground">Architecture:</strong> the browser talks
          to Next.js; Next.js calls the Python estimator backend; the Python backend
          calls the Task 1 ML service and writes history to PostgreSQL. The ML service
          is never called directly from the browser.
        </p>
      </section>
    </div>
  );
}
