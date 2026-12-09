import Link from "next/link";
import { ArrowLeft, Scale, TriangleAlert } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { CompareChart } from "@/components/estimator/compare-chart";
import { CompareTable } from "@/components/estimator/compare-table";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ApiError, getComparison } from "@/lib/api/estimator";
import type { Estimate } from "@/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Compare Estimates",
};

function parseIds(value: string | string[] | undefined): string[] {
  const raw = Array.isArray(value) ? value[0] : value;
  if (!raw) return [];
  return Array.from(
    new Set(
      raw
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean),
    ),
  );
}

export default async function ComparePage({
  searchParams,
}: {
  searchParams: Promise<{ ids?: string | string[] }>;
}) {
  const params = await searchParams;
  const ids = parseIds(params.ids);

  if (ids.length !== 2) {
    return (
      <EmptyState
        icon={<Scale className="h-6 w-6" />}
        title="Select exactly two estimates"
        description="Open the shared history and choose two records. Comparison is deliberately limited to two properties."
        action={
          <Button asChild>
            <Link href="/estimator/history">Open history</Link>
          </Button>
        }
      />
    );
  }

  let estimates: Estimate[] | null = null;
  let errorMessage: string | null = null;
  try {
    const response = await getComparison(ids);
    estimates = response.estimates;
  } catch (error) {
    errorMessage =
      error instanceof ApiError
        ? error.message
        : "The comparison could not be loaded.";
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">Compare two estimates</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Side-by-side inputs, predicted values, warnings, and the price difference.
          </p>
        </div>
        <Button asChild variant="outline">
          <Link href="/estimator/history">
            <ArrowLeft className="h-4 w-4" />
            Back to history
          </Link>
        </Button>
      </div>

      {errorMessage ? (
        <Alert variant="destructive">
          <TriangleAlert className="h-4 w-4" />
          <AlertTitle>Comparison unavailable</AlertTitle>
          <AlertDescription>{errorMessage}</AlertDescription>
        </Alert>
      ) : null}

      {estimates && estimates.length === 2 ? (
        <div className="space-y-5">
          <Card>
            <CardHeader>
              <CardTitle>Predicted value</CardTitle>
              <CardDescription>
                Bars are absolute predicted prices; the table shows the delta.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <CompareChart estimates={estimates} />
            </CardContent>
          </Card>
          <CompareTable estimates={estimates} />
        </div>
      ) : null}
    </div>
  );
}
