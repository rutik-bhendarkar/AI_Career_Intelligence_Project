"use client";

import { useEffect, useState, type ReactNode } from "react";
import { Header } from "./header";
import { Sidebar } from "./sidebar";

export function AppShell({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const closeOnEscape = (event: KeyboardEvent) => { if (event.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, []);
  return <div className="min-h-screen bg-canvas lg:grid lg:grid-cols-[16rem_1fr]"><div className="hidden lg:block"><Sidebar /></div>{open && <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu"><button className="absolute inset-0 bg-slate-950/40" onClick={() => setOpen(false)} aria-label="Close navigation" /><div className="relative h-full"><Sidebar mobile onNavigate={() => setOpen(false)} /></div></div>}<div className="min-w-0"><Header onMenu={() => setOpen(true)} /><main className="mx-auto w-full max-w-screen-2xl p-4 sm:p-6 lg:p-8">{children}</main></div></div>;
}
