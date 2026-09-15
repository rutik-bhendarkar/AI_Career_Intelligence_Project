"use client";

import type { ReactNode } from "react";
import { AuthProvider } from "@/lib/auth-context";
import { GuestProvider } from "@/lib/guest-context";
import { ThemeProvider } from "@/lib/theme-context";

export function AppProviders({ children }: { children: ReactNode }) {
  return <ThemeProvider><AuthProvider><GuestProvider>{children}</GuestProvider></AuthProvider></ThemeProvider>;
}
