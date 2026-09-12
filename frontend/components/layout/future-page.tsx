import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/states";
import { PageIntro } from "./page-intro";

export function FuturePage({ title, description }: { title: string; description: string }) {
  return <><PageIntro eyebrow="Workspace" title={title} description={description} /><Card><EmptyState title={`${title} is ready for your data`} description="This foundation keeps the interface clear while the connected workflow is introduced in a later phase." /></Card></>;
}
