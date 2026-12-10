"use client";

import { Calculator, Loader2, RotateCcw, Sparkles } from "lucide-react";

import { PredictionResult } from "@/components/estimator/prediction-result";
import { Alert, AlertDescription } from "@/components/ui/alert";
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
import { useEstimatorForm } from "@/hooks/use-estimator-form";
import { FEATURE_HINTS, FEATURE_LABELS } from "@/lib/features";
import type { HouseFeatures, ModelInfo } from "@/types";

const fields: {
  name: keyof HouseFeatures;
  step: string;
  min: number;
  max?: number;
  placeholder: string;
}[] = [
  { name: "square_footage", step: "1", min: 1, placeholder: "1550" },
  { name: "bedrooms", step: "0.5", min: 0, placeholder: "3" },
  { name: "bathrooms", step: "0.5", min: 0, placeholder: "2" },
  { name: "year_built", step: "1", min: 1800, max: 2100, placeholder: "1997" },
  { name: "lot_size", step: "100", min: 1, placeholder: "6800" },
  {
    name: "distance_to_city_center",
    step: "0.1",
    min: 0,
    placeholder: "4.1",
  },
  { name: "school_rating", step: "0.1", min: 0, max: 10, placeholder: "7.6" },
];

export function EstimatorForm({ modelInfo }: { modelInfo: ModelInfo | null }) {
  const {
    form,
    label,
    setLabel,
    result,
    error,
    isPending,
    onSubmit,
    fillExample,
    resetForm,
  } = useEstimatorForm();

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader className="flex-row items-start justify-between gap-4">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Calculator className="h-5 w-5 text-primary" aria-hidden="true" />
              Property details
            </CardTitle>
            <CardDescription className="mt-1">
              Enter all seven features. The backend validates the values again before
              calling the model.
            </CardDescription>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={fillExample}>
            <Sparkles className="h-4 w-4" />
            Fill example
          </Button>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} noValidate className="space-y-5">
            <div className="grid gap-5 sm:grid-cols-2">
              {fields.map((field) => {
                const fieldError = form.formState.errors[field.name];
                const errorId = `${field.name}-error`;
                return (
                  <div key={field.name} className="space-y-2">
                    <Label htmlFor={field.name}>{FEATURE_LABELS[field.name]}</Label>
                    <Input
                      id={field.name}
                      type="number"
                      inputMode="decimal"
                      step={field.step}
                      min={field.min}
                      max={field.max}
                      placeholder={field.placeholder}
                      aria-invalid={fieldError ? true : undefined}
                      aria-describedby={fieldError ? errorId : undefined}
                      {...form.register(field.name, { valueAsNumber: true })}
                    />
                    {fieldError ? (
                      <p id={errorId} className="text-xs text-destructive">
                        {fieldError.message}
                      </p>
                    ) : (
                      <p className="text-xs text-muted-foreground">
                        {FEATURE_HINTS[field.name]}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>

            <div className="space-y-2">
              <Label htmlFor="label">Label (optional)</Label>
              <Input
                id="label"
                value={label}
                onChange={(event) => setLabel(event.target.value)}
                maxLength={80}
                placeholder="e.g. Oak Street house"
              />
              <p className="text-xs text-muted-foreground">
                Shown in the shared history so you can find this record again.
              </p>
            </div>

            {error ? (
              <Alert variant="destructive" role="alert">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            ) : null}

            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" disabled={isPending}>
                {isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Calculator className="h-4 w-4" />
                )}
                {isPending ? "Estimating…" : "Estimate value"}
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={resetForm}
                disabled={isPending}
              >
                <RotateCcw className="h-4 w-4" />
                Reset
              </Button>
              {modelInfo ? (
                <span className="text-xs text-muted-foreground">
                  Model {modelInfo.model_version} · {modelInfo.algorithm}
                </span>
              ) : null}
            </div>
          </form>
        </CardContent>
      </Card>

      {result ? (
        <PredictionResult estimate={result} modelInfo={modelInfo} />
      ) : (
        <Card className="border-dashed">
          <CardContent className="py-10 text-center">
            <p className="text-sm font-medium">Your estimate will appear here.</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Fill the form or use the example values to try the model.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
