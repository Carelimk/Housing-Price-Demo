import { TriangleAlert } from "lucide-react";

import { EstimatorForm } from "@/components/estimator/estimator-form";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { ApiError, getModelInfo } from "@/lib/api/estimator";
import { formatCurrency } from "@/lib/format";
import type { ModelInfo } from "@/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Property Value Estimator",
};

export default async function EstimatorPage() {
  let modelInfo: ModelInfo | null = null;
  let modelError: string | null = null;

  try {
    modelInfo = await getModelInfo();
  } catch (error) {
    modelError =
      error instanceof ApiError
        ? error.message
        : "Model information could not be loaded.";
  }

  return (
    <div className="space-y-6">
      {modelError ? (
        <Alert variant="warning">
          <TriangleAlert className="h-4 w-4" />
          <AlertTitle>Model information unavailable</AlertTitle>
          <AlertDescription>
            {modelError} You can still submit the form; the backend will use the live
            prediction service.
          </AlertDescription>
        </Alert>
      ) : null}

      {modelInfo ? (
        <Card>
          <CardContent className="grid gap-4 pt-5 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-foreground">
                Model
              </p>
              <p className="mt-1 font-medium">
                {modelInfo.algorithm}{" "}
                <Badge variant="secondary" className="ml-1">
                  v{modelInfo.model_version}
                </Badge>
              </p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-foreground">
                Hold-out MAE
              </p>
              <p className="mt-1 font-medium">{formatCurrency(modelInfo.metrics.mae)}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-foreground">
                Hold-out RMSE
              </p>
              <p className="mt-1 font-medium">{formatCurrency(modelInfo.metrics.rmse)}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-foreground">
                Hold-out R²
              </p>
              <p className="mt-1 font-medium">{modelInfo.metrics.r2.toFixed(4)}</p>
            </div>
          </CardContent>
        </Card>
      ) : null}

      <EstimatorForm modelInfo={modelInfo} />
    </div>
  );
}
