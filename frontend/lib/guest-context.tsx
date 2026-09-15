"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { leaveGuestSession, readGuestSession, startGuestSession } from "./guest-session";

interface GuestState {
  /** Display name of the local guest session, or null when not in Guest Mode. */
  guestName: string | null;
  isGuest: boolean;
  /** True until the browser-stored session has been restored after mount. */
  isLoading: boolean;
  startGuest(name: string): string;
  leaveGuest(): void;
}

const GuestContext = createContext<GuestState | null>(null);

/**
 * Single source of truth for Guest / Demo Mode. The session is restored in an
 * effect (never during render) so server and client markup match and refreshing
 * or reopening the browser keeps the guest signed into the local session.
 */
export function GuestProvider({ children }: { children: ReactNode }) {
  const [guestName, setGuestName] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    setGuestName(readGuestSession()?.name ?? null);
    setIsLoading(false);
  }, []);

  const startGuest = useCallback((name: string) => {
    const stored = startGuestSession(name);
    setGuestName(stored);
    return stored;
  }, []);

  const leaveGuest = useCallback(() => {
    leaveGuestSession();
    setGuestName(null);
  }, []);

  const value = useMemo(
    () => ({ guestName, isGuest: guestName !== null, isLoading, startGuest, leaveGuest }),
    [guestName, isLoading, startGuest, leaveGuest],
  );
  return <GuestContext.Provider value={value}>{children}</GuestContext.Provider>;
}

export function useGuest(): GuestState {
  const context = useContext(GuestContext);
  if (!context) throw new Error("useGuest must be used within GuestProvider.");
  return context;
}

/** Shared "leave Guest Mode" behaviour: clear the local session, then return to the start page. */
export function useLeaveGuestMode(): () => void {
  const { leaveGuest } = useGuest();
  const router = useRouter();
  return useCallback(() => {
    leaveGuest();
    router.replace("/start");
  }, [leaveGuest, router]);
}