"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "../../lib/auth-context";

/** Wrap page content to redirect only after persisted-session restoration completes. */
export function ProtectedRoute({ children, redirectTo = "/login" }: { children: ReactNode; redirectTo?: string }) {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !user) {
      router.replace(redirectTo);
    }
  }, [isLoading, redirectTo, router, user]);

  if (isLoading) {
    return (
      <div className="grid min-h-screen place-items-center bg-canvas text-foreground">
        <div className="rounded-panel border border-border bg-surface px-5 py-3 text-sm font-medium text-muted">
          Loading your workspace…
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="grid min-h-screen place-items-center bg-canvas text-foreground">
        <div className="rounded-panel border border-border bg-surface px-5 py-3 text-sm font-medium text-muted">
          Redirecting to login…
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
