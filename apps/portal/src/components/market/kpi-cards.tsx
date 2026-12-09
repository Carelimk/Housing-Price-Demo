import { DollarSign, GraduationCap, Home, Ruler } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatCurrency, formatNumber } from "@/lib/format";
import type { MarketOverview } from "@/types/market";

export function KpiCards({ overview }: { overview: MarketOverview }) {
  const items = [
    {
      label: "Matching properties",
      value: formatNumber(overview.property_count),
      hint: overview.min_price
        ? `${formatCurrency(overview.min_price)} – ${formatCurrency(overview.max_price ?? overview.min_price)}`
        : "No matching rows",
      icon: Home,
    },
    {
      label: "Median price",
      value: overview.median_price ? formatCurrency(overview.median_price) : "—",
      hint: "50th percentile of matching rows",
      icon: DollarSign,
    },
    {
      label: "Average price / sqft",
      value: overview.average_price_per_sqft
        ? `$${overview.average_price_per_sqft.toFixed(2)}`
        : "—",
      hint: "Price divided by square footage",
      icon: Ruler,
    },
    {
      label: "Average school rating",
      value: overview.average_school_rating
        ? overview.average_school_rating.toFixed(2)
        : "—",
      hint: "Observed 0–10 rating scale",
      icon: GraduationCap,
    },
  ];

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <Card key={item.label}>
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                <Icon className="h-4 w-4 text-primary" aria-hidden="true" />
                {item.label}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-semibold tracking-tight">{item.value}</p>
              <p className="mt-1 text-xs text-muted-foreground">{item.hint}</p>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
