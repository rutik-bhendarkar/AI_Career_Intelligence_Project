"use client";

import { useId, useState, type ReactNode } from "react";
import { cn } from "@/lib/cn";

export function Tabs({ tabs, initialTab }: { tabs: Array<{ id: string; label: string; content: ReactNode }>; initialTab?: string }) {
  const [active, setActive] = useState(initialTab ?? tabs[0]?.id);
  const id = useId();
  return <div><div role="tablist" aria-label="Sections" className="flex gap-1 border-b border-border">{tabs.map((tab) => <button key={tab.id} id={`${id}-${tab.id}`} role="tab" aria-selected={active === tab.id} aria-controls={`${id}-${tab.id}-panel`} className={cn("border-b-2 px-3 py-2 text-sm font-semibold", active === tab.id ? "border-primary text-primary" : "border-transparent text-muted hover:text-foreground")} onClick={() => setActive(tab.id)}>{tab.label}</button>)}</div>{tabs.map((tab) => active === tab.id && <div key={tab.id} id={`${id}-${tab.id}-panel`} role="tabpanel" aria-labelledby={`${id}-${tab.id}`} className="pt-5">{tab.content}</div>)}</div>;
}
