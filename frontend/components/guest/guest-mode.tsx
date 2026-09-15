"use client";

import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useGuest, useLeaveGuestMode } from "@/lib/guest-context";

/** Compact, non-intrusive workspace indicator that the session is not an account. */
export function GuestModePill() {
  const { isGuest, isLoading } = useGuest();
  if (isLoading || !isGuest) return null;
  return <Link href="/profile" className="hidden items-center gap-1.5 rounded-full border border-primary/30 bg-primary/10 px-3 py-1.5 text-xs font-bold text-primary transition hover:bg-primary/15 sm:inline-flex" title="Guest Mode: this career session is stored locally on this device.">Guest Mode</Link>;
}

/** Leaves Guest Mode (clearing only the local guest keys) and returns to the start page. */
export function LeaveGuestModeButton({ className, label = "Leave Guest Mode" }: { className?: string; label?: string }) {
  const leaveGuestMode = useLeaveGuestMode();
  return <Button variant="secondary" className={className} onClick={leaveGuestMode}>{label}</Button>;
}

/**
 * Explains the guest session on the dashboard: what works now, what is stored
 * locally, and how to persist work later. Purely informational, never alarming.
 */
export function GuestModeBanner({ className }: { className?: string }) {
  const { isGuest, guestName } = useGuest();
  if (!isGuest) return null;
  return <section aria-label="Guest Mode status" className={`mb-7 flex flex-wrap items-center justify-between gap-4 rounded-panel border border-primary/25 bg-primary/5 p-4 ${className ?? ""}`}>
    <div className="flex min-w-0 items-start gap-3">
      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-primary/15 text-sm font-bold text-primary" aria-hidden="true">✦</span>
      <div className="min-w-0">
        <p className="flex flex-wrap items-center gap-2 text-sm font-bold">Guest Mode <Badge className="bg-surface">Local Career Session</Badge></p>
        <p className="mt-1 text-xs leading-5 text-muted">Your career session is saved locally on this device{guestName ? ` for ${guestName}` : ""}. Analysis and exploration work right now &mdash; sign in later to save everything permanently.</p>
      </div>
    </div>
    <div className="flex flex-wrap items-center gap-2">
      <Link href="/login" className="rounded-lg border border-border bg-surface px-3 py-2 text-xs font-semibold text-primary transition hover:bg-surface-muted">Sign in later</Link>
      <LeaveGuestModeButton className="h-9 px-3 text-xs" />
    </div>
  </section>;
}