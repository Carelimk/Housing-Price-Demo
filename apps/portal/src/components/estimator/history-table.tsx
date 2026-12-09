"use client";

import Link from "next/link";
import { ArrowRight, Scale } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useComparisonSelection } from "@/hooks/use-comparison-selection";
import { formatCurrency, formatDateTime } from "@/lib/format";
import type { Estimate } from "@/types";

export function HistoryTable({ items }: { items: Estimate[] }) {
  const {
    selected,
    toggle,
    clear,
    canCompare,
    compareHref,
    isSelected,
    isDisabled,
  } = useComparisonSelection();

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border bg-card p-3">
        <div className="flex items-center gap-2 text-sm">
          <Scale className="h-4 w-4 text-primary" aria-hidden="true" />
          <span className="font-medium">{selected.length} of 2 selected</span>
          <span className="text-muted-foreground">for comparison</span>
        </div>
        <div className="flex items-center gap-2">
          <Button type="button" variant="ghost" size="sm" onClick={clear} disabled={!selected.length}>
            Clear
          </Button>
          {canCompare ? (
            <Button asChild size="sm">
              <Link href={compareHref}>
                Compare selected
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          ) : (
            <Button size="sm" disabled>
              Compare selected
            </Button>
          )}
        </div>
      </div>

      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-10">
                <span className="sr-only">Select</span>
              </TableHead>
              <TableHead>Property</TableHead>
              <TableHead>Created</TableHead>
              <TableHead className="text-right">Predicted value</TableHead>
              <TableHead>Model</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {items.map((estimate) => {
              const checked = isSelected(estimate.id);
              return (
                <TableRow key={estimate.id} data-state={checked ? "selected" : undefined}>
                  <TableCell>
                    <input
                      type="checkbox"
                      className="h-4 w-4 accent-teal-700"
                      checked={checked}
                      disabled={isDisabled(estimate.id)}
                      onChange={() => toggle(estimate.id)}
                      aria-label={`Select ${estimate.label || "estimate"} for comparison`}
                    />
                  </TableCell>
                  <TableCell>
                    <div className="font-medium">{estimate.label || "Untitled estimate"}</div>
                    <div className="text-xs text-muted-foreground">
                      {estimate.house.square_footage.toLocaleString()} sq ft ·{" "}
                      {estimate.house.bedrooms} bd · {estimate.house.bathrooms} ba ·{" "}
                      {estimate.house.year_built}
                    </div>
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {formatDateTime(estimate.created_at)}
                  </TableCell>
                  <TableCell className="text-right font-semibold">
                    {formatCurrency(estimate.predicted_price)}
                  </TableCell>
                  <TableCell>
                    <Badge variant="secondary">{estimate.model_version}</Badge>
                    {estimate.warnings.length > 0 ? (
                      <div className="mt-1 text-xs text-amber-700">
                        {estimate.warnings.length} warning
                        {estimate.warnings.length === 1 ? "" : "s"}
                      </div>
                    ) : null}
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}
