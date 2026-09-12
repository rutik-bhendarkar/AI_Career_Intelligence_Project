import type { ReactNode } from "react";
import { Badge } from "@/components/ui/badge";

export function PageIntro({ eyebrow, title, description, action }: { eyebrow?: string; title: string; description: string; action?: ReactNode }) {
  return <header className="mb-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between"><div>{eyebrow && <Badge>{eyebrow}</Badge>}<h1 className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl">{title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-muted sm:text-base">{description}</p></div>{action}</header>;
}
