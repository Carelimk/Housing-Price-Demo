import Link from "next/link";
import {
  ArrowLeft,
  BarChart3,
  Database,
  Download,
  Filter,
  LineChart,
  Server,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export const metadata = {
  title: "Market Analysis",
};

export default function MarketPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="max-w-3xl">
        <Badge variant="outline" className="mb-4">
          App 2 · Placeholder
        </Badge>
        <h1 className="text-3xl font-semibold tracking-tight">Property Market Analysis</h1>
        <p className="mt-3 text-muted-foreground">
          This route is reserved for App 2 and the Java Spring Boot backend. The shared
          layout, navigation, and design system are already in place so the dashboard
          can be added without reworking the portal.
        </p>
      </div>

      <Card className="mt-8">
        <CardHeader>
          <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-muted text-muted-foreground">
            <BarChart3 className="h-5 w-5" aria-hidden="true" />
          </div>
          <CardTitle>Planned capabilities</CardTitle>
          <CardDescription>
            Task 2 App 2 requirements, intentionally not implemented in this iteration.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[
            {
              icon: LineChart,
              title: "Interactive dashboard",
              text: "Market visualisations backed by aggregate statistics.",
            },
            {
              icon: Filter,
              title: "Segment filters",
              text: "Explore the housing dataset by price, size, and rating bands.",
            },
            {
              icon: Server,
              title: "Java backend",
              text: "Spring Boot 3.4.4 on Java 21 with caching and REST endpoints.",
            },
            {
              icon: Database,
              title: "Read-only data access",
              text: "Aggregates come from the Task 1 training database, not App 1 history.",
            },
            {
              icon: Download,
              title: "CSV and PDF export",
              text: "Download filtered market tables for offline analysis.",
            },
            {
              icon: BarChart3,
              title: "What-if analysis",
              text: "Use the shared ML service to explore hypothetical properties.",
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="rounded-lg border bg-muted/20 p-4">
                <Icon className="h-5 w-5 text-primary" aria-hidden="true" />
                <h2 className="mt-3 text-sm font-semibold">{item.title}</h2>
                <p className="mt-1 text-sm text-muted-foreground">{item.text}</p>
              </div>
            );
          })}
        </CardContent>
      </Card>

      <Button asChild variant="outline" className="mt-6">
        <Link href="/">
          <ArrowLeft className="h-4 w-4" />
          Back to overview
        </Link>
      </Button>
    </div>
  );
}
