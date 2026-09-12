import { Button } from "./button";
import type { ReactNode } from "react";

export function LoadingState({ label = "Loading" }: { label?: string }) { return <div role="status" className="flex min-h-40 items-center justify-center text-sm text-muted"><span className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-primary border-t-transparent" />{label}…</div>; }
export function Skeleton({ className = "" }: { className?: string }) { return <div aria-hidden="true" className={`animate-pulse rounded-md bg-surface-muted ${className}`} />; }
export function EmptyState({ title, description, action }: { title: string; description: string; action?: ReactNode }) { return <div className="flex min-h-48 flex-col items-center justify-center text-center"><h2 className="font-semibold">{title}</h2><p className="mt-2 max-w-sm text-sm text-muted">{description}</p>{action && <div className="mt-4">{action}</div>}</div>; }
export function ErrorState({ title = "Something went wrong", description, onRetry }: { title?: string; description: string; onRetry?: () => void }) { return <div role="alert" className="rounded-lg border border-danger/30 bg-danger/10 p-4"><h2 className="font-semibold text-danger">{title}</h2><p className="mt-1 text-sm text-muted">{description}</p>{onRetry && <Button variant="secondary" className="mt-3" onClick={onRetry}>Try again</Button>}</div>; }
