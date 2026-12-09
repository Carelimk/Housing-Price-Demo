import type { NextRequest } from "next/server";

import { MARKET_API_BASE } from "@/lib/api/market";

export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  try {
    const upstream = await fetch(
      `${MARKET_API_BASE}/api/v1/market/export.pdf?${request.nextUrl.searchParams.toString()}`,
      { cache: "no-store" },
    );
    if (!upstream.ok) {
      return new Response("Export failed", { status: upstream.status });
    }
    return new Response(upstream.body, {
      headers: {
        "Content-Type": "application/pdf",
        "Content-Disposition": "attachment; filename=market-properties.pdf",
      },
    });
  } catch {
    return new Response("Market analysis service is unavailable", { status: 503 });
  }
}
