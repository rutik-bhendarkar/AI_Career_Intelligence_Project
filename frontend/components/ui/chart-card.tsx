import type { ReactNode } from "react";
import { Card } from "./card";

export function ChartCard({ title, description, children }: { title: string; description?: string; children: ReactNode }) {
  return <Card><header className="mb-4"><h2 className="font-semibold">{title}</h2>{description && <p className="mt-1 text-sm text-muted">{description}</p>}</header>{children}</Card>;
}
