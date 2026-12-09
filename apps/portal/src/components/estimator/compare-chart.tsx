"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { formatCompactCurrency, formatPreciseCurrency } from "@/lib/format";
import type { Estimate } from "@/types";

export function CompareChart({ estimates }: { estimates: Estimate[] }) {
  const data = estimates.map((estimate, index) => ({
    name: estimate.label || `Estimate ${index + 1}`,
    value: estimate.predicted_price,
  }));

  return (
    <div className="h-[280px] w-full" aria-hidden="true">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 8, left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="name" tick={{ fontSize: 11 }} />
          <YAxis
            tickFormatter={(value) => formatCompactCurrency(Number(value))}
            tick={{ fontSize: 11 }}
            width={64}
          />
          <Tooltip
            formatter={(value) => formatPreciseCurrency(Number(value))}
            contentStyle={{
              borderRadius: 8,
              border: "1px solid var(--border)",
              fontSize: 12,
            }}
          />
          <Bar dataKey="value" radius={[4, 4, 0, 0]}>
            {data.map((entry, index) => (
              <Cell key={entry.name} fill={index === 0 ? "#0f766e" : "#0d9488"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
