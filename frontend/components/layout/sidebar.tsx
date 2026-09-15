"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useGuest } from "@/lib/guest-context";
import { cn } from "@/lib/cn";
import { AiBrandIcon } from "@/components/ui/ai-brand-icon";

type NavIconName =
  | "dashboard"
  | "career"
  | "skills"
  | "learning"
  | "roadmap"
  | "resume"
  | "interview"
  | "progress"
  | "mentor"
  | "profile";

const mainLinks = [
  { label: "Dashboard", href: "/dashboard", icon: "dashboard" },
  { label: "Career", href: "/career", icon: "career" },
  { label: "Skills", href: "/skills", icon: "skills" },
  { label: "Learning", href: "/learning", icon: "learning" },
  { label: "Roadmap", href: "/roadmap", icon: "roadmap" },
  { label: "Resume", href: "/resume", icon: "resume" },
  { label: "Interview", href: "/interview", icon: "interview" },
] as const;

const personalLinks = [
  { label: "Progress", href: "/progress", icon: "progress" },
  { label: "AI Mentor", href: "/mentor", icon: "mentor" },
  { label: "Profile", href: "/profile", icon: "profile" },
] as const;

function BrandMark() {
  return <AiBrandIcon size={26} />;
}

function NavIcon({ name, active }: { name: NavIconName; active?: boolean }) {
  const stroke = active ? "currentColor" : "currentColor";

  const common = {
    width: 18,
    height: 18,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke,
    strokeWidth: 1.9,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true,
  };

  switch (name) {
    case "dashboard":
      return (
        <svg {...common}>
          <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
          <rect x="13.5" y="3.5" width="7" height="4.5" rx="1.5" />
          <rect x="13.5" y="13.5" width="7" height="7" rx="1.5" />
          <rect x="3.5" y="13.5" width="7" height="4.5" rx="1.5" />
        </svg>
      );
    case "career":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="7.5" />
          <path d="M12 4.5V12L16 14.5" />
          <path d="M12 12L8 16" />
        </svg>
      );
    case "skills":
      return (
        <svg {...common}>
          <path d="M9 8.5V5.5C9 4.7 9.7 4 10.5 4H13.5C14.3 4 15 4.7 15 5.5V8.5" />
          <path d="M7 9.5C7 8.2 8.1 7.2 9.4 7.2H14.6C15.9 7.2 17 8.2 17 9.5V12.5C17 13.8 15.9 14.8 14.6 14.8H9.4C8.1 14.8 7 13.8 7 12.5V9.5Z" />
          <path d="M12 14.8V19.5" />
          <path d="M9.5 19.5H14.5" />
        </svg>
      );
    case "learning":
      return (
        <svg {...common}>
          <path d="M4 6.5C4 5.7 4.7 5 5.5 5H10.7C11.4 5 12.1 5.3 12.6 5.8L13.9 7.1C14.4 7.6 15.1 7.9 15.8 7.9H18.5C19.3 7.9 20 8.6 20 9.4V16.5C20 17.3 19.3 18 18.5 18H5.5C4.7 18 4 17.3 4 16.5V6.5Z" />
          <path d="M4 11H20" />
          <path d="M8 12.5V8.5" />
        </svg>
      );
    case "roadmap":
      return (
        <svg {...common}>
          <path d="M5 19C6.8 19 8.2 17.6 8.2 15.8C8.2 14 6.8 12.6 5 12.6C3.2 12.6 1.8 14 1.8 15.8C1.8 17.6 3.2 19 5 19Z" />
          <path d="M19 9C20.8 9 22.2 7.6 22.2 5.8C22.2 4 20.8 2.6 19 2.6C17.2 2.6 15.8 4 15.8 5.8C15.8 7.6 17.2 9 19 9Z" />
          <path d="M8.2 15.8H15.8" />
          <path d="M19 9V15.5C19 16.8 17.8 18 16.5 18H8.2" />
        </svg>
      );
    case "resume":
      return (
        <svg {...common}>
          <path d="M8 4.5H14L18.5 9V17.5C18.5 18.3 17.8 19 17 19H8C7.2 19 6.5 18.3 6.5 17.5V6.5C6.5 5.7 7.2 4.5 8 4.5Z" />
          <path d="M14 4.5V9H18.5" />
          <path d="M9 13H15" />
          <path d="M9 16H15" />
        </svg>
      );
    case "interview":
      return (
        <svg {...common}>
          <path d="M6.5 18.5L4 20V7.5C4 6.7 4.7 6 5.5 6H18.5C19.3 6 20 6.7 20 7.5V14.5C20 15.3 19.3 16 18.5 16H8.5L6.5 18.5Z" />
          <path d="M8.5 10H15.5" />
          <path d="M8.5 13H13.5" />
        </svg>
      );
    case "progress":
      return (
        <svg {...common}>
          <path d="M4 15.5L9.5 10L12.5 13L20 5.5" />
          <path d="M15.5 5.5H20V10" />
        </svg>
      );
    case "mentor":
      return (
        <svg {...common}>
          <rect x="4.5" y="6.5" width="15" height="11" rx="3" />
          <path d="M8 18.5V20.5H16V18.5" />
          <path d="M9.5 11.5H14.5" />
          <path d="M12 9V14" />
        </svg>
      );
    case "profile":
      return (
        <svg {...common}>
          <circle cx="12" cy="8" r="3.5" />
          <path d="M5.5 18.5C6.7 15.8 9.1 14.2 12 14.2C14.9 14.2 17.3 15.8 18.5 18.5" />
        </svg>
      );
    default:
      return null;
  }
}

function NavGroup({ title, items, onNavigate }: { title: string; items: readonly { label: string; href: string; icon: NavIconName }[]; onNavigate?: () => void }) {
  const pathname = usePathname();

  return (
    <nav aria-label={title}>
      <p className="mb-3 px-3 text-[10.5px] font-bold uppercase tracking-[0.18em] text-muted/80">{title}</p>
      <ul className="space-y-1.5">
        {items.map(({ label, href, icon }) => {
          const active = pathname === href || pathname.startsWith(`${href}/`);

          return (
            <li key={href}>
              <Link
                href={href}
                onClick={onNavigate}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] font-medium transition-all duration-200 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/40 focus-visible:ring-offset-2 focus-visible:ring-offset-surface",
                  active
                    ? "bg-violet-100 text-violet-700 shadow-sm ring-1 ring-violet-200 dark:bg-violet-500/15 dark:text-violet-200 dark:ring-violet-400/20"
                    : "text-muted hover:bg-surface-muted hover:text-foreground"
                )}
              >
                <span
                  className={cn(
                    "flex h-[18px] w-[18px] items-center justify-center",
                    active ? "text-violet-600 dark:text-violet-200" : "text-muted group-hover:text-foreground"
                  )}
                  aria-hidden="true"
                >
                  <NavIcon name={icon} active={active} />
                </span>
                <span className="truncate">{label}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

export function Brand() {
  return (
    <Link href="/dashboard" className="flex items-center gap-3 px-2 py-2">
      <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-violet-200/80 bg-gradient-to-br from-violet-500 via-indigo-500 to-sky-500 shadow-[0_10px_24px_rgba(90,110,255,0.24)] dark:border-violet-400/25" aria-hidden="true">
        <BrandMark />
      </span>
      <span className="text-[17px] font-semibold tracking-[-0.03em] text-foreground">AI Career Intel</span>
    </Link>
  );
}

export function Sidebar({ mobile = false, onNavigate }: { mobile?: boolean; onNavigate?: () => void }) {
  const { isGuest } = useGuest();
  return (
    <aside
      className={cn(
        "flex h-full flex-col border-r border-border bg-surface px-3 py-4",
        mobile ? "w-72" : "w-[17rem]"
      )}
    >
      <Brand />

      <div className="mt-7 space-y-7">
        <NavGroup title="MAIN" items={mainLinks} onNavigate={onNavigate} />
        <NavGroup title="PERSONAL" items={personalLinks} onNavigate={onNavigate} />
      </div>

      <p className="mt-auto px-3 pb-1 pt-6 text-xs leading-5 text-muted">
        {isGuest ? "Guest Mode: this career session is saved locally on this device." : "Your career information is private to your account."}
      </p>
    </aside>
  );
}
