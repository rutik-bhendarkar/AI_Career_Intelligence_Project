"use client";

import { useCallback, useState, type FormEvent } from "react";
import { PageIntro } from "@/components/layout/page-intro";
import { Badge, Button, Card, EmptyState, ErrorState, Input, LoadingState, Textarea } from "@/components/ui";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";
import type { RoadmapMilestone, RoadmapResult } from "@/types/career";

export function RoadmapPage() {
  const list = useResource(useCallback(() => careerService.roadmaps(), []));
  const [created, setCreated] = useState<RoadmapResult>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [updates, setUpdates] = useState<Record<number, string>>({});

  async function generate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(undefined);
    try {
      setCreated(await careerService.generateRoadmap({ target_role: String(form.get("role") ?? ""), skills: String(form.get("skills") ?? ""), title: String(form.get("title") ?? "") || undefined }));
      void list.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Roadmap generation failed.");
    } finally {
      setBusy(false);
    }
  }

  async function update(roadmapId: number, order: number, status: string, value: number) {
    try {
      await careerService.updateRoadmapProgress({ roadmap_id: roadmapId, milestone_order: order, status, completion_percent: value });
      setUpdates((current) => ({ ...current, [order]: status }));
      void list.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Couldn't save roadmap progress. Please try again.");
    }
  }

  const savedRoadmap = list.data?.[0];
  const active = created ?? (savedRoadmap?.roadmap_data?.milestones ? { roadmap_id: savedRoadmap.id, target_role: savedRoadmap.target_role, milestones: savedRoadmap.roadmap_data.milestones } : undefined);
  const statusFor = (milestone: RoadmapMilestone) => updates[milestone.week] ?? milestone.status ?? "upcoming";
  const progressCount = active?.milestones.filter((milestone) => statusFor(milestone) === "completed").length ?? 0;

  return <>
    <PageIntro eyebrow="Roadmap Intelligence" title="Career Roadmap" description="Step-by-step plan to achieve your goals." />
    <div className="roadmap-overview"><Card className="roadmap-goal-card"><div className="roadmap-card-heading"><div><p className="section-kicker">Your direction</p><h2 className="section-title">{active?.target_role ?? "Choose your next target"}</h2><p className="section-description">{savedRoadmap?.summary ?? "Generate a staged plan from your current skills and career goal."}</p></div><span className="roadmap-spark" aria-hidden="true">◇</span></div><div className="roadmap-overview-stats"><div><span>Current stage</span><strong>{active ? `${progressCount} of ${active.milestones.length} complete` : "Not started"}</strong></div><div><span>Progress</span><strong>{active && active.milestones.length ? `${Math.round(progressCount / active.milestones.length * 100)}%` : "Not available"}</strong></div></div></Card><Card><div className="roadmap-card-heading"><div><p className="section-kicker">Build a plan</p><h2 className="section-title">Create a roadmap</h2></div></div><form className="mt-5 space-y-4" onSubmit={generate}><label className="form-label">Career Goal / Target Role<Input className="mt-1.5" name="role" required placeholder="Machine Learning Engineer" /></label><label className="form-label">Current Skills<Textarea className="mt-1.5" name="skills" required placeholder="Python, SQL, statistics" /></label><label className="form-label">Roadmap Title <span className="font-normal text-muted">(optional)</span><Input className="mt-1.5" name="title" placeholder="My transition plan" /></label><Button type="submit" disabled={busy}>{busy ? "Generating..." : "Create Roadmap"}<span aria-hidden="true"> →</span></Button></form>{error && <div className="mt-4"><ErrorState description={error} /></div>}</Card></div>
    <Card className="mt-6"><div className="roadmap-card-heading"><div><p className="section-kicker">Your path</p><h2 className="section-title">Roadmap Timeline</h2><p className="section-description">Move through each returned milestone at your own pace.</p></div><div className="roadmap-status-legend"><span><i className="timeline-dot completed" />Completed</span><span><i className="timeline-dot progress" />In Progress</span><span><i className="timeline-dot upcoming" />Upcoming</span></div></div>{busy ? <LoadingState label="Building your roadmap" /> : active ? <ol className="roadmap-timeline">{active.milestones.map((milestone, index) => { const status = statusFor(milestone); return <li key={milestone.week} className="roadmap-step"><span className={`roadmap-marker ${status}`} aria-hidden="true">{index + 1}</span><div className="roadmap-step-card"><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="font-bold">{milestone.topic}</p>{milestone.phase && <p className="mt-1 text-sm text-muted">{milestone.phase}</p>}</div><span className={`roadmap-status ${status}`}>{status === "in_progress" ? "In Progress" : status === "completed" ? "Completed" : "Upcoming"}</span></div>{milestone.practice_task && <p className="mt-3 text-sm leading-6 text-muted">{milestone.practice_task}</p>}<div className="mt-4 flex flex-wrap gap-2"><Button variant="secondary" className="h-8 px-3 text-xs" onClick={() => void update(active.roadmap_id, milestone.week, "in_progress", 50)}>Mark in progress</Button><Button className="h-8 px-3 text-xs" onClick={() => void update(active.roadmap_id, milestone.week, "completed", 100)}>Complete</Button></div></div></li>; })}</ol> : <EmptyState title="No career roadmap yet" description="Create a roadmap to see its real stages, practice tasks, and progress controls." action={<span className="text-sm text-muted">Use the form above to get started.</span>} />}</Card>
    <Card className="mt-6"><div className="flex items-center justify-between gap-3"><div><p className="section-kicker">Saved plans</p><h2 className="section-title">Saved Roadmaps</h2></div><span className="text-xs text-muted">{list.data?.length ?? 0} saved</span></div>{list.loading ? <LoadingState /> : list.error ? <ErrorState description={list.error} onRetry={list.refresh} /> : list.data?.length ? <div className="saved-roadmap-grid">{list.data.map((roadmap) => <div key={roadmap.id} className="saved-roadmap-row"><div><p className="font-semibold">{roadmap.title}</p><p className="mt-1 text-sm text-muted">Target: {roadmap.target_role}</p></div><Badge>{roadmap.status}</Badge></div>)}</div> : <EmptyState title="No saved roadmaps" description="Generated roadmaps are stored only for your account." />}</Card>
  </>;
}