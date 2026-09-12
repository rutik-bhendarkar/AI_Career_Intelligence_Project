import { ChartCard } from "@/components/ui/chart-card";
import { EmptyState } from "@/components/ui/states";

/** A data-safe chart boundary for future real API-backed visualizations. */
export function ChartPlaceholder({ title, description }: { title: string; description: string }) {
  return <ChartCard title={title} description={description}><EmptyState title="No chart data yet" description="A visualization will appear after real account data is available." /></ChartCard>;
}
