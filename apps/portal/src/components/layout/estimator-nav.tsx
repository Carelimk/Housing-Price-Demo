"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Calculator, History, Scale } from "lucide-react";

import { cn } from "@/lib/utils";

const items = [
  { href: "/estimator", label: "New estimate", icon: Calculator },
  { href: "/estimator/history", label: "History", icon: History },
  { href: "/estimator/compare", label: "Compare", icon: Scale },
];

export function EstimatorNav() {
  const pathname = usePathname();

  return (
    <nav
      aria-label="Estimator sections"
      className="flex flex-wrap gap-1 rounded-lg border bg-card p-1"
    >
      {items.map((item) => {
        const active =
          item.href === "/estimator"
            ? pathname === "/estimator"
            : pathname.startsWith(item.href);
        const Icon = item.icon;
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors",
              active
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-muted hover:text-foreground",
            )}
          >
            <Icon className="h-4 w-4" aria-hidden="true" />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
