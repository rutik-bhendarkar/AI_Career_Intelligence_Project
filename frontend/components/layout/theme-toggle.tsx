"use client";

import { useTheme } from "@/lib/theme-context";

export function ThemeToggle() {
  const { theme, toggleTheme } = useTheme();
  const isDark = theme === "dark";
  return <button type="button" onClick={toggleTheme} className="inline-flex h-9 w-14 items-center rounded-full border border-border bg-surface-muted p-1" aria-label={`Switch to ${isDark ? "light" : "dark"} mode`} title={`Switch to ${isDark ? "light" : "dark"} mode`}><span className={`grid h-7 w-7 place-items-center rounded-full bg-surface text-sm shadow-sm ${isDark ? "translate-x-5" : "translate-x-0"}`} aria-hidden="true">{isDark ? "☾" : "☀"}</span></button>;
}
