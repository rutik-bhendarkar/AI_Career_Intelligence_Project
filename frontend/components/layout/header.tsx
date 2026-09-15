"use client";

import { useState } from "react";
import { GuestModePill } from "@/components/guest/guest-mode";
import { ThemeToggle } from "./theme-toggle";
import { UserMenu } from "./user-menu";

export function Header({ onMenu }: { onMenu: () => void }) {
  const [query, setQuery] = useState("");
  return <header className="flex h-16 items-center gap-3 border-b border-border bg-surface px-4 sm:px-6"><button className="grid h-9 w-9 place-items-center rounded-lg text-lg hover:bg-surface-muted lg:hidden" onClick={onMenu} aria-label="Open navigation">☰</button><form className="hidden max-w-md flex-1 sm:block" role="search" onSubmit={(event) => event.preventDefault()}><label className="sr-only" htmlFor="site-search">Search workspace</label><input id="site-search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search workspace" className="h-9 w-full rounded-lg border border-border bg-surface-muted px-3 text-sm placeholder:text-muted focus:outline-none" /></form><div className="ml-auto flex items-center gap-2"><GuestModePill /><button className="grid h-9 w-9 place-items-center rounded-lg border border-border bg-surface text-sm hover:bg-surface-muted" aria-label="Notifications" title="Notifications">◌</button><ThemeToggle /><UserMenu /></div></header>;
}
