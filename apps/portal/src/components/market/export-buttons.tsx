import { Download, FileText } from "lucide-react";

import { Button } from "@/components/ui/button";
import { queryToSearchParams } from "@/lib/market-query";
import type { MarketQuery } from "@/types/market";

export function ExportButtons({ query }: { query: MarketQuery }) {
  const params = queryToSearchParams(query);
  params.delete("page");
  params.delete("size");
  const suffix = params.toString();

  return (
    <div className="flex flex-wrap gap-2">
      <Button asChild variant="outline" size="sm">
        <a href={`/market/export/csv?${suffix}`} download>
          <Download className="h-4 w-4" />
          Export CSV
        </a>
      </Button>
      <Button asChild variant="outline" size="sm">
        <a href={`/market/export/pdf?${suffix}`} download>
          <FileText className="h-4 w-4" />
          Export PDF
        </a>
      </Button>
    </div>
  );
}
