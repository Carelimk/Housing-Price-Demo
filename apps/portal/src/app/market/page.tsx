import { BarChart3, Database } from "lucide-react";

import { ExportButtons } from "@/components/market/export-buttons";
import { KpiCards } from "@/components/market/kpi-cards";
import { MarketBarChart } from "@/components/market/market-bar-chart";
import { MarketExplorer } from "@/components/market/market-explorer";
import { MarketFilters } from "@/components/market/market-filters";
import { Badge } from "@/components/ui/badge";
import {
  MarketApiError,
  getMarketFilters,
  getMarketModelInfo,
  getMarketOverview,
  getMarketProperties,
  getMarketStatistics,
} from "@/lib/api/market";
import { formatFilterSummary, filterKey, parseMarketQuery } from "@/lib/market-query";
import type { MarketModelInfo, MarketQuery } from "@/types/market";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Market Analysis",
};

export default async function MarketPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const query: MarketQuery = parseMarketQuery(params);

  let modelInfo: MarketModelInfo | null = null;
  try {
    modelInfo = await getMarketModelInfo();
  } catch (error) {
    if (!(error instanceof MarketApiError)) throw error;
  }

  const [filters, overview, priceBands, bedroomStats, schoolBands, properties] =
    await Promise.all([
      getMarketFilters(),
      getMarketOverview(query),
      getMarketStatistics("price_band", query),
      getMarketStatistics("bedrooms", query),
      getMarketStatistics("school_band", query),
      getMarketProperties(query),
    ]);

  const explorerQuery: MarketQuery = {
    ...query,
    page: properties.page,
    size: properties.size,
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="outline">App 2</Badge>
            <Badge variant="secondary">
              <Database className="mr-1 h-3 w-3" aria-hidden="true" />
              {overview.property_count} properties
            </Badge>
            {modelInfo ? (
              <Badge variant="secondary">Model {modelInfo.model_version}</Badge>
            ) : null}
          </div>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">
            Property Market Analysis
          </h1>
          <p className="mt-1 max-w-3xl text-sm text-muted-foreground">
            Explore price segments, compare property characteristics, and test a
            what-if scenario against a selected baseline.
          </p>
        </div>
        <ExportButtons query={explorerQuery} />
      </div>

      <MarketFilters
        key={filterKey(query)}
        options={filters}
        initial={query}
      />

      <div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
        <BarChart3 className="h-4 w-4 text-primary" aria-hidden="true" />
        <span>{formatFilterSummary(query)}</span>
      </div>

      <KpiCards overview={overview} />

      <div className="grid gap-5 lg:grid-cols-3">
        <MarketBarChart
          title="Price distribution"
          description="Number of properties in each price band."
          data={priceBands.buckets}
          metric="property_count"
        />
        <MarketBarChart
          title="Average price by bedrooms"
          description="Average price and sample count for each bedroom count."
          data={bedroomStats.buckets}
          metric="average_price"
        />
        <MarketBarChart
          title="Average price by school band"
          description="How price changes across observed school-rating bands."
          data={schoolBands.buckets}
          metric="average_price"
        />
      </div>

      <MarketExplorer
        rows={properties.items}
        total={properties.total}
        page={properties.page}
        size={properties.size}
        sort={query.sort}
        direction={query.direction}
        query={explorerQuery}
        options={filters}
      />

      <section className="rounded-lg border bg-card p-4 text-sm text-muted-foreground">
        <strong className="text-foreground">Demo note:</strong> the dataset contains 50
        synthetic properties. Filter counts and averages describe this dataset only, not
        a real housing market. What-if predictions use the shared Task 1 model and are
        not persisted.
      </section>
    </div>
  );
}
