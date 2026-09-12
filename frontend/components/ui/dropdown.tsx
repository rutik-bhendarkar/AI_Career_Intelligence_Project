"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

export function Dropdown({ trigger, children }: { trigger: (open: boolean) => ReactNode; children: ReactNode }) {
  const [open, setOpen] = useState(false); const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { const close = (event: MouseEvent) => { if (!ref.current?.contains(event.target as Node)) setOpen(false); }; document.addEventListener("mousedown", close); return () => document.removeEventListener("mousedown", close); }, []);
  return <div ref={ref} className="relative"><button type="button" onClick={() => setOpen((value) => !value)} aria-haspopup="menu" aria-expanded={open}>{trigger(open)}</button>{open && <div role="menu" className="absolute right-0 z-40 mt-2 w-52 rounded-lg border border-border bg-surface p-1 shadow-panel">{children}</div>}</div>;
}
