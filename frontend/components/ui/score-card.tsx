import { Card } from "./card";

export function ScoreCard({ title, value, description }: { title: string; value?: string | number; description?: string }) {
  return <Card className="space-y-1"><p className="text-sm font-medium text-muted">{title}</p><p className="text-2xl font-bold tracking-tight">{value ?? "—"}</p>{description && <p className="text-sm text-muted">{description}</p>}</Card>;
}
