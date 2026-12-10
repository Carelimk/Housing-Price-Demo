"use client";

import { useEffect, useState, useTransition } from "react";
import { Calculator, Loader2, TriangleAlert } from "lucide-react";

import { runWhatIfAction } from "@/actions/market";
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
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { formatPreciseCurrency } from "@/lib/format";
import type { MarketFilterOptions, MarketProperty, WhatIfResult } from "@/types/market";

const fields = [
  { key: "squareFootage", label: "Square footage", step: "1", min: 1 },
  { key: "bedrooms", label: "Bedrooms", step: "0.5", min: 0 },
  { key: "bathrooms", label: "Bathrooms", step: "0.5", min: 0 },
  { key: "yearBuilt", label: "Year built", step: "1", min: 1800 },
  { key: "lotSize", label: "Lot size", step: "100", min: 1 },
  { key: "distanceToCityCenter", label: "Distance to centre", step: "0.1", min: 0 },
  { key: "schoolRating", label: "School rating", step: "0.1", min: 0 },
] as const;

type Values = Record<(typeof fields)[number]["key"], number>;

function valuesFrom(property: MarketProperty): Values {
  return {
    squareFootage: property.square_footage,
    bedrooms: property.bedrooms,
    bathrooms: property.bathrooms,
    yearBuilt: property.year_built,
    lotSize: property.lot_size,
    distanceToCityCenter: property.distance_to_city_center,
    schoolRating: property.school_rating,
  };
}

export function WhatIfPanel({
  baseline,
  options,
}: {
  baseline: MarketProperty | null;
  options: MarketFilterOptions;
}) {
  const [values, setValues] = useState<Values | null>(
    baseline ? valuesFrom(baseline) : null,
  );
  const [result, setResult] = useState<WhatIfResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  useEffect(() => {
    setValues(baseline ? valuesFrom(baseline) : null);
    setResult(null);
    setError(null);
  }, [baseline]);

  if (!baseline || !values) {
    return (
      <Card className="border-dashed">
        <CardContent className="py-10 text-center text-sm text-muted-foreground">
          Select a property from the table to run a what-if scenario.
        </CardContent>
      </Card>
    );
  }

  const activeBaseline = baseline;
  const activeValues = values;

  function update(key: keyof Values, raw: string) {
    setValues((current) => (current ? { ...current, [key]: Number(raw) } : current));
  }

  function submit() {
    startTransition(async () => {
      setError(null);
      const response = await runWhatIfAction({
        baselineId: activeBaseline.id,
        house: activeValues,
      });
      if (response.ok) {
        setResult(response.result);
      } else {
        setError(response.message);
      }
    });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <Calculator className="h-4 w-4 text-primary" aria-hidden="true" />
          What-if scenario
        </CardTitle>
        <CardDescription>
          Baseline #{baseline.id} · {formatPreciseCurrency(baseline.price)}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-2">
          {fields.map((field) => (
            <div key={field.key} className="space-y-1.5">
              <Label htmlFor={`what-if-${field.key}`}>{field.label}</Label>
              <Input
                id={`what-if-${field.key}`}
                type="number"
                step={field.step}
                min={field.min}
                value={Number.isFinite(values[field.key]) ? values[field.key] : ""}
                onChange={(event) => update(field.key, event.target.value)}
              />
            </div>
          ))}
        </div>

        <p className="text-xs text-muted-foreground">
          Observed ranges: sqft {options.square_footage.min}–{options.square_footage.max} · school{" "}
          {options.school_rating.min}–{options.school_rating.max} · distance{" "}
          {options.distance_to_city_center.min}–{options.distance_to_city_center.max}
        </p>

        {error ? (
          <Alert variant="destructive">
            <TriangleAlert className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        ) : null}

        <Button type="button" onClick={submit} disabled={isPending}>
          {isPending ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Calculator className="h-4 w-4" />
          )}
          {isPending ? "Running…" : "Run what-if"}
        </Button>

        {result ? (
          <div className="space-y-3 rounded-lg border bg-muted/30 p-4" aria-live="polite">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm text-muted-foreground">Predicted value</p>
              <Badge variant="secondary">Model {result.model_version}</Badge>
            </div>
            <p className="text-2xl font-semibold text-primary">
              {formatPreciseCurrency(result.predicted_price)}
            </p>
            <p
              className={
                result.delta >= 0
                  ? "text-sm font-medium text-emerald-700"
                  : "text-sm font-medium text-red-700"
              }
            >
              {result.delta >= 0 ? "+" : ""}
              {formatPreciseCurrency(result.delta)} vs baseline
            </p>
            {result.warnings.length > 0 ? (
              <ul className="space-y-1 text-xs text-amber-800">
                {result.warnings.map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </ul>
            ) : null}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
