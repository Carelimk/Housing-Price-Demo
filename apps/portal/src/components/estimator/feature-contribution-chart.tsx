"use client";

import { useMemo } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { FEATURE_KEYS, FEATURE_LABELS } from "@/lib/features";
import { formatCompactCurrency, formatPreciseCurrency } from "@/lib/format";
import type { HouseFeatures, ModelInfo } from "@/types";

export function FeatureContributionChart({
  house,
  modelInfo,
}: {
  house: HouseFeatures;
  modelInfo: ModelInfo;
}) {
  const data = useMemo(
    () =>
      FEATURE_KEYS.map((key) => {
        const coefficient = modelInfo.coefficients[key] ?? 0;
        const value = coefficient * house[key];
        return {
          key,
          label: FEATURE_LABELS[key],
          value,
        };
      }).sort((a, b) => Math.abs(b.value) - Math.abs(a.value)),
    [house, modelInfo],
  );

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold">Model-term contribution</h3>
          <p className="text-xs text-muted-foreground">
            coefficient × input value; not a causal effect
          </p>
        </div>
        <span className="text-xs text-muted-foreground">
          Intercept: {formatPreciseCurrency(modelInfo.intercept)}
        </span>
      </div>
      <div className="h-[290px] w-full" aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            layout="vertical"
            margin={{ top: 4, right: 24, bottom: 4, left: 8 }}
          >
            <CartesianGrid strokeDasharray="3 3" horizontal={false} />
            <XAxis
              type="number"
              tickFormatter={(value) => formatCompactCurrency(Number(value))}
              tick={{ fontSize: 11 }}
            />
            <YAxis
              type="category"
              dataKey="label"
              width={145}
              tick={{ fontSize: 11 }}
            />
            <Tooltip
              formatter={(value) => formatPreciseCurrency(Number(value))}
              contentStyle={{
                borderRadius: 8,
                border: "1px solid var(--border)",
                fontSize: 12,
              }}
            />
            <ReferenceLine x={0} stroke="var(--muted-foreground)" />
            <Bar dataKey="value" radius={[0, 4, 4, 0]}>
              {data.map((entry) => (
                <Cell
                  key={entry.key}
                  fill={entry.value >= 0 ? "#0f766e" : "#dc2626"}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <table className="sr-only">
        <caption>Feature contribution values</caption>
        <thead>
          <tr>
            <th>Feature</th>
            <th>Contribution</th>
          </tr>
        </thead>
        <tbody>
          {data.map((row) => (
            <tr key={row.key}>
              <th>{row.label}</th>
              <td>{formatPreciseCurrency(row.value)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
