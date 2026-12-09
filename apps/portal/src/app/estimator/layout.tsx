import { EstimatorNav } from "@/components/layout/estimator-nav";

export default function EstimatorLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-primary">
            App 1
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">
            Property Value Estimator
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
            Model-backed estimates from seven property features, with a shared history
            and a two-property comparison view.
          </p>
        </div>
        <EstimatorNav />
      </div>
      {children}
    </div>
  );
}
