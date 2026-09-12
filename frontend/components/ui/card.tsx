import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/cn";

export function Card({ className, children, ...props }: HTMLAttributes<HTMLDivElement> & { children: ReactNode }) {
  return <section className={cn("rounded-panel border border-border bg-surface p-5 shadow-panel", className)} {...props}>{children}</section>;
}
