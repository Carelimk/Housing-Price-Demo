"use client";

import Link from "next/link";
import { ArrowRight, History, TriangleAlert } from "lucide-react";

import { FeatureContributionChart } from "@/components/estimator/feature-contribution-chart";
import { PredictionTable } from "@/components/estimator/prediction-table";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatDateTime, formatPreciseCurrency } from "@/lib/format";
import type { Estimate, ModelInfo } from "@/types";

export function PredictionResult({
  estimate,
  modelInfo,
}: {
  estimate: Estimate;
  modelInfo: ModelInfo | null;
}) {
  return (
    <div className="space-y-4" aria-live="polite">
      <Card className="overflow-hidden border-primary/20">
        <CardHeader className="bg-primary/5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <CardDescription>Estimated property value</CardDescription>
              <CardTitle className="mt-1 text-4xl tracking-tight text-primary">
                {formatPreciseCurrency(estimate.predicted_price)}
              </CardTitle>
              <p className="mt-2 text-sm text-muted-foreground">
                {estimate.label || "Untitled estimate"} ·{" "}
                {formatDateTime(estimate.created_at)}
              </p>
            </div>
            <Badge variant="secondary">Model {estimate.model_version}</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4 pt-5">
          {estimate.warnings.length > 0 ? (
            <Alert variant="warning">
              <TriangleAlert className="h-4 w-4" />
              <AlertTitle>Outside the training range</AlertTitle>
              <AlertDescription>
                <ul className="list-disc space-y-1 pl-4">
                  {estimate.warnings.map((warning) => (
                    <li key={warning}>{warning}</li>
                  ))}
                </ul>
              </AlertDescription>
            </Alert>
          ) : null}

          {modelInfo ? (
            <FeatureContributionChart house={estimate.house} modelInfo={modelInfo} />
          ) : (
            <p className="text-sm text-muted-foreground">
              Model information is temporarily unavailable, so the contribution chart
              cannot be shown.
            </p>
          )}

          <div className="grid gap-4 lg:grid-cols-2">
            <div>
              <h3 className="mb-2 text-sm font-semibold">Input features</h3>
              <PredictionTable house={estimate.house} />
            </div>
            <div className="flex flex-col justify-between gap-4 rounded-lg border bg-muted/30 p-4">
              <div>
                <h3 className="text-sm font-semibold">What next?</h3>
                <p className="mt-1 text-sm text-muted-foreground">
                  This estimate is already in the shared demo history. Pick exactly two
                  records there to compare them side by side.
                </p>
              </div>
              <Button asChild variant="outline">
                <Link href="/estimator/history">
                  <History className="h-4 w-4" />
                  Open history
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
