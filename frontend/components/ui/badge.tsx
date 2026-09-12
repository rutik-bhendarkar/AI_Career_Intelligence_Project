import type { HTMLAttributes } from "react";
import { cn } from "@/lib/cn";

export function Badge({ className, children, ...props }: HTMLAttributes<HTMLSpanElement>) {
  return <span className={cn("inline-flex items-center rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary", className)} {...props}>{children}</span>;
}
