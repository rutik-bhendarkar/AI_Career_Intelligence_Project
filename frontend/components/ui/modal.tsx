"use client";

import { useEffect, type ReactNode } from "react";
import { Button } from "./button";

export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  useEffect(() => { if (!open) return; const close = (event: KeyboardEvent) => { if (event.key === "Escape") onClose(); }; window.addEventListener("keydown", close); return () => window.removeEventListener("keydown", close); }, [open, onClose]);
  if (!open) return null;
  return <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/45 p-4" role="presentation" onMouseDown={onClose}><section className="w-full max-w-lg rounded-panel border border-border bg-surface p-6 shadow-panel" role="dialog" aria-modal="true" aria-labelledby="modal-title" onMouseDown={(event) => event.stopPropagation()}><div className="mb-5 flex items-start justify-between gap-4"><h2 id="modal-title" className="text-lg font-bold">{title}</h2><Button variant="ghost" className="h-8 w-8 px-0" onClick={onClose} aria-label="Close dialog">×</Button></div>{children}</section></div>;
}
