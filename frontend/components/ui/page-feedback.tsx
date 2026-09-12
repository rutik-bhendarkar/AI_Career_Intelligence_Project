import type { ReactNode } from "react";
import { ErrorState, LoadingState, Skeleton } from "./states";

export function PageLoading({ cards = 3 }: { cards?: number }) { return <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{Array.from({ length: cards }, (_, index) => <Skeleton key={index} className="h-36" />)}</div>; }
export function QueryState({ loading, error, onRetry, children }: { loading: boolean; error?: string; onRetry?: () => void; children: ReactNode }) { if (loading) return <LoadingState />; if (error) return <ErrorState description={error} onRetry={onRetry} />; return <>{children}</>; }
