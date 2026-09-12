import { cn } from "@/lib/cn";

export function ProgressBar({ value, label, className }: { value: number; label?: string; className?: string }) {
  const bounded = Math.max(0, Math.min(100, value));
  return <div className={cn("space-y-2", className)}>{label && <div className="flex justify-between text-sm"><span className="text-muted">{label}</span><span className="font-semibold">{bounded}%</span></div>}<div className="h-2 overflow-hidden rounded-full bg-surface-muted"><div className="h-full rounded-full bg-primary" style={{ width: `${bounded}%` }} /></div></div>;
}

export function CircularProgress({ value, label, size = 92 }: { value: number; label?: string; size?: number }) {
  const bounded = Math.max(0, Math.min(100, value));
  const radius = 38;
  const circumference = 2 * Math.PI * radius;
  return <div className="inline-flex flex-col items-center gap-2"><svg width={size} height={size} viewBox="0 0 92 92" role="img" aria-label={label ?? `${bounded}% complete`}><circle cx="46" cy="46" r={radius} fill="none" stroke="rgb(var(--surface-muted))" strokeWidth="8" /><circle cx="46" cy="46" r={radius} fill="none" stroke="rgb(var(--primary))" strokeWidth="8" strokeLinecap="round" strokeDasharray={circumference} strokeDashoffset={circumference * (1 - bounded / 100)} transform="rotate(-90 46 46)" /><text x="46" y="51" textAnchor="middle" className="fill-foreground text-lg font-bold">{bounded}%</text></svg>{label && <span className="text-sm text-muted">{label}</span>}</div>;
}
