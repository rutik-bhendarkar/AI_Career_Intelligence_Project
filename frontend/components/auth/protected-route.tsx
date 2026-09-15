"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "../../lib/auth-context";
import { useGuest } from "../../lib/guest-context";
import { hasWorkspaceIdentity } from "../../lib/guest-session";

/**
 * Wrap page content to redirect only after persisted-session restoration completes.
 *
 * Workspace access is granted to either a signed-in account or a local Guest/Demo
 * session, so the career workspace stays usable while the login flow's database is
 * unavailable. Guests are never sent to /login (that would loop); they return to
 * the start page. Set `allowGuest={false}` to require a real account again.
 */
export function ProtectedRoute({ children, redirectTo = "/start", allowGuest = true }: { children: ReactNode; redirectTo?: string; allowGuest?: boolean }) {
  const { user, isLoading } = useAuth();
  const { guestName, isLoading: guestLoading } = useGuest();
  const router = useRouter();
  const restoring = isLoading || guestLoading;
  const hasIdentity = hasWorkspaceIdentity(Boolean(user), guestName, allowGuest);

  useEffect(() => {
    if (!restoring && !hasIdentity) {
      router.replace(redirectTo);
    }
  }, [hasIdentity, redirectTo, restoring, router]);

  if (restoring) {
    return (
      <div className="grid min-h-screen place-items-center bg-canvas text-foreground">
        <div className="rounded-panel border border-border bg-surface px-5 py-3 text-sm font-medium text-muted">
          Loading your workspace…
        </div>
      </div>
    );
  }

  if (!hasIdentity) {
    return (
      <div className="grid min-h-screen place-items-center bg-canvas text-foreground">
        <div className="rounded-panel border border-border bg-surface px-5 py-3 text-sm font-medium text-muted">
          Taking you to the start page…
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
