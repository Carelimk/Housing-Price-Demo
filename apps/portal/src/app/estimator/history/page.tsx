import Link from "next/link";
import { ArrowLeft, ArrowRight, History, TriangleAlert } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { HistoryTable } from "@/components/estimator/history-table";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ApiError, getHistory } from "@/lib/api/estimator";
import type { HistoryResponse } from "@/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Estimate History",
};

const PAGE_SIZE = 10;

function parsePage(value: string | string[] | undefined): number {
  const raw = Array.isArray(value) ? value[0] : value;
  const parsed = Number.parseInt(raw ?? "1", 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 1;
}

export default async function HistoryPage({
  searchParams,
}: {
  searchParams: Promise<{ page?: string | string[] }>;
}) {
  const params = await searchParams;
  const page = parsePage(params.page);

  let history: HistoryResponse | null = null;
  let errorMessage: string | null = null;
  try {
    history = await getHistory(page, PAGE_SIZE);
  } catch (error) {
    errorMessage =
      error instanceof ApiError ? error.message : "History could not be loaded.";
  }

  const totalPages = history ? Math.max(1, Math.ceil(history.total / history.limit)) : 1;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">Shared demo history</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Newest first. This demonstration intentionally shares one history across all
            visitors; no login is required.
          </p>
        </div>
        <Button asChild>
          <Link href="/estimator">New estimate</Link>
        </Button>
      </div>

      {errorMessage ? (
        <Alert variant="destructive">
          <TriangleAlert className="h-4 w-4" />
          <AlertTitle>History unavailable</AlertTitle>
          <AlertDescription>{errorMessage}</AlertDescription>
        </Alert>
      ) : null}

      {history && history.items.length === 0 ? (
        <EmptyState
          icon={<History className="h-6 w-6" />}
          title="No estimates yet"
          description="Create the first estimate to populate the shared history."
          action={
            <Button asChild>
              <Link href="/estimator">Create an estimate</Link>
            </Button>
          }
        />
      ) : null}

      {history && history.items.length > 0 ? (
        <>
          <HistoryTable items={history.items} />
          <div className="flex items-center justify-between gap-3">
            <p className="text-sm text-muted-foreground">
              Page {page} of {totalPages} · {history.total} total
            </p>
            <div className="flex gap-2">
              {page <= 1 ? (
                <Button variant="outline" size="sm" disabled>
                  <ArrowLeft className="h-4 w-4" />
                  Previous
                </Button>
              ) : (
                <Button asChild variant="outline" size="sm">
                  <Link href={`/estimator/history?page=${page - 1}`}>
                    <ArrowLeft className="h-4 w-4" />
                    Previous
                  </Link>
                </Button>
              )}
              {page >= totalPages ? (
                <Button variant="outline" size="sm" disabled>
                  Next
                  <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button asChild variant="outline" size="sm">
                  <Link href={`/estimator/history?page=${page + 1}`}>
                    Next
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              )}
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
