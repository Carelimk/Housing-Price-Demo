"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown, Database, SearchX } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { WhatIfPanel } from "@/components/market/what-if-panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { formatCurrency, formatNumber } from "@/lib/format";
import { queryToSearchParams } from "@/lib/market-query";
import type {
  MarketFilterOptions,
  MarketProperty,
  MarketQuery,
} from "@/types/market";

const columns: Array<{ key: string; label: string; numeric?: boolean }> = [
  { key: "square_footage", label: "Sq ft", numeric: true },
  { key: "bedrooms", label: "Beds", numeric: true },
  { key: "bathrooms", label: "Baths", numeric: true },
  { key: "year_built", label: "Year", numeric: true },
  { key: "school_rating", label: "School", numeric: true },
  { key: "price", label: "Price", numeric: true },
  { key: "price_per_sqft", label: "Price/sqft", numeric: true },
];

function sortHref(
  query: MarketQuery,
  key: string,
  direction: string,
): string {
  const params = queryToSearchParams({
    ...query,
    sort: key,
    direction,
    page: 1,
  });
  return `/market?${params.toString()}`;
}

export function MarketExplorer({
  rows,
  total,
  page,
  size,
  sort,
  direction,
  query,
  options,
}: {
  rows: MarketProperty[];
  total: number;
  page: number;
  size: number;
  sort: string;
  direction: string;
  query: MarketQuery;
  options: MarketFilterOptions;
}) {
  const [selectedId, setSelectedId] = useState<number | null>(rows[0]?.id ?? null);

  useEffect(() => {
    if (!rows.length) {
      setSelectedId(null);
      return;
    }
    setSelectedId((current) =>
      current && rows.some((row) => row.id === current) ? current : rows[0].id,
    );
  }, [rows]);

  const selected = rows.find((row) => row.id === selectedId) ?? null;
  const totalPages = Math.max(1, Math.ceil(total / size));
  const pageHref = (target: number) => {
    const params = queryToSearchParams({ ...query, page: target });
    return `/market?${params.toString()}`;
  };

  if (!rows.length) {
    return (
      <EmptyState
        icon={<SearchX className="h-6 w-6" />}
        title="No properties match these filters"
        description="Broaden the price range or clear one of the segment filters to see results."
        action={
          <Button asChild variant="outline">
            <Link href="/market">Reset filters</Link>
          </Button>
        }
      />
    );
  }

  return (
    <div className="grid gap-5 xl:grid-cols-[1.65fr_1fr]">
      <Card className="min-w-0">
        <CardHeader className="flex-row items-start justify-between gap-3">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <Database className="h-4 w-4 text-primary" aria-hidden="true" />
              Property table
            </CardTitle>
            <CardDescription>
              {formatNumber(total)} matching properties · page {page} of {totalPages}
            </CardDescription>
          </div>
          <Badge variant="secondary">{sort.replaceAll("_", " ")} {direction}</Badge>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="overflow-x-auto rounded-lg border">
            <Table className="min-w-[820px]">
              <TableHeader>
                <TableRow>
                  <TableHead className="w-10">Use</TableHead>
                  <TableHead>ID</TableHead>
                  {columns.map((column) => {
                    const active = sort === column.key;
                    const nextDirection = active && direction === "asc" ? "desc" : "asc";
                    return (
                      <TableHead
                        key={column.key}
                        className={column.numeric ? "text-right" : undefined}
                        aria-sort={active ? (direction === "asc" ? "ascending" : "descending") : "none"}
                      >
                        <Link
                          href={sortHref(query, column.key, nextDirection)}
                          className="inline-flex items-center gap-1 hover:text-foreground"
                        >
                          {column.label}
                          {active ? (
                            direction === "asc" ? (
                              <ArrowUp className="h-3 w-3" />
                            ) : (
                              <ArrowDown className="h-3 w-3" />
                            )
                          ) : (
                            <ArrowUpDown className="h-3 w-3 opacity-40" />
                          )}
                        </Link>
                      </TableHead>
                    );
                  })}
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((row) => (
                  <TableRow
                    key={row.id}
                    data-state={selectedId === row.id ? "selected" : undefined}
                    className="cursor-pointer"
                    onClick={() => setSelectedId(row.id)}
                  >
                    <TableCell>
                      <input
                        type="radio"
                        name="baseline"
                        checked={selectedId === row.id}
                        onChange={() => setSelectedId(row.id)}
                        aria-label={`Use property ${row.id} as the what-if baseline`}
                        className="h-4 w-4 accent-teal-700"
                      />
                    </TableCell>
                    <TableCell className="font-medium">{row.id}</TableCell>
                    <TableCell className="text-right">{formatNumber(row.square_footage)}</TableCell>
                    <TableCell className="text-right">{row.bedrooms}</TableCell>
                    <TableCell className="text-right">{row.bathrooms}</TableCell>
                    <TableCell className="text-right">{row.year_built}</TableCell>
                    <TableCell className="text-right">{row.school_rating}</TableCell>
                    <TableCell className="text-right font-semibold">
                      {formatCurrency(row.price)}
                    </TableCell>
                    <TableCell className="text-right text-muted-foreground">
                      ${row.price_per_sqft.toFixed(2)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-muted-foreground">
              Select a row to use it as the what-if baseline.
            </p>
            <div className="flex gap-2">
              {page <= 1 ? (
                <Button variant="outline" size="sm" disabled>
                  Previous
                </Button>
              ) : (
                <Button asChild variant="outline" size="sm">
                  <Link href={pageHref(page - 1)}>Previous</Link>
                </Button>
              )}
              {page >= totalPages ? (
                <Button variant="outline" size="sm" disabled>
                  Next
                </Button>
              ) : (
                <Button asChild variant="outline" size="sm">
                  <Link href={pageHref(page + 1)}>Next</Link>
                </Button>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      <WhatIfPanel baseline={selected} options={options} />
    </div>
  );
}
