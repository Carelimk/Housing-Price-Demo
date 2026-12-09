"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatCompactCurrency, formatCurrency, formatNumber } from "@/lib/format";
import type { StatisticBucket } from "@/types/market";

export function MarketBarChart({
  title,
  description,
  data,
  metric,
}: {
  title: string;
  description: string;
  data: StatisticBucket[];
  metric: "property_count" | "average_price";
}) {
  const isCount = metric === "property_count";
  const empty = data.length === 0 || data.every((item) => item.property_count === 0);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>
        {empty ? (
          <div className="flex h-[250px] items-center justify-center rounded-lg border border-dashed text-sm text-muted-foreground">
            No properties match the current filters.
          </div>
        ) : (
          <>
            <div className="h-[250px] w-full" aria-hidden="true">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data} margin={{ top: 8, right: 8, bottom: 8, left: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                  <YAxis
                    width={64}
                    tick={{ fontSize: 11 }}
                    tickFormatter={(value) =>
                      isCount
                        ? formatNumber(Number(value))
                        : formatCompactCurrency(Number(value))
                    }
                  />
                  <Tooltip
                    formatter={(value, _name, entry) => {
                      const bucket = entry.payload as StatisticBucket;
                      const formatted = isCount
                        ? formatNumber(Number(value))
                        : formatCurrency(Number(value));
                      return [`${formatted} · n=${bucket.property_count}`, title];
                    }}
                    contentStyle={{
                      borderRadius: 8,
                      border: "1px solid var(--border)",
                      fontSize: 12,
                    }}
                  />
                  <Bar dataKey={metric} fill="#0f766e" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <table className="sr-only">
              <caption>{title}</caption>
              <thead>
                <tr>
                  <th>Segment</th>
                  <th>Properties</th>
                  <th>Average price</th>
                </tr>
              </thead>
              <tbody>
                {data.map((item) => (
                  <tr key={item.label}>
                    <th>{item.label}</th>
                    <td>{item.property_count}</td>
                    <td>{item.average_price ? formatCurrency(item.average_price) : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </CardContent>
    </Card>
  );
}
