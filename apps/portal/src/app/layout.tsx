import type { Metadata } from "next";

import { SiteHeader } from "@/components/layout/site-header";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Housing Price Portal",
    template: "%s | Housing Price Portal",
  },
  description:
    "Unified property value estimator and market analysis portal powered by a Scikit-learn model.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="antialiased">
        <div className="flex min-h-screen flex-col">
          <SiteHeader />
          <main className="flex-1">{children}</main>
          <footer className="border-t bg-card">
            <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-6 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6">
              <p>Housing Price Demo · Task 2 portal</p>
              <p>
                Estimates are demonstration outputs, not financial or valuation advice.
              </p>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
