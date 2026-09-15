"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Dropdown } from "@/components/ui/dropdown";
import { useAuth } from "@/lib/auth-context";
import { useGuest, useLeaveGuestMode } from "@/lib/guest-context";

function initialsOf(name: string) {
  return name.split(" ").map((part) => part[0]).join("").slice(0, 2).toUpperCase() || "?";
}

export function UserMenu() {
  const { user, logout } = useAuth();
  const { guestName, isGuest } = useGuest();
  const router = useRouter();
  const leaveGuestMode = useLeaveGuestMode();
  const initials = initialsOf(guestName ?? user?.full_name ?? "");
  const displayName = guestName ?? user?.full_name ?? "Account";
  const signOut = () => void logout().finally(() => router.replace("/login"));

  return <Dropdown trigger={() => <span className="flex items-center gap-2 rounded-lg px-1.5 py-1 text-sm hover:bg-surface-muted"><span className="grid h-7 w-7 place-items-center rounded-full bg-primary/15 text-xs font-bold text-primary">{initials}</span><span className="hidden max-w-28 truncate font-medium sm:inline">{displayName}</span><span aria-hidden="true">⌄</span></span>}><Link role="menuitem" href="/profile" className="block rounded-md px-3 py-2 text-sm hover:bg-surface-muted">Profile</Link>{isGuest ? <><span role="presentation" className="block px-3 pb-1 pt-2 text-[11px] font-bold uppercase tracking-[0.12em] text-muted">Guest / Demo</span><button role="menuitem" className="w-full rounded-md px-3 py-2 text-left text-sm hover:bg-surface-muted" onClick={leaveGuestMode}>Leave Guest Mode</button><Link role="menuitem" href="/login" className="block rounded-md px-3 py-2 text-sm hover:bg-surface-muted">Sign in to save permanently</Link></> : <button role="menuitem" className="w-full rounded-md px-3 py-2 text-left text-sm hover:bg-surface-muted" onClick={signOut}>Log out</button>}</Dropdown>;
}
