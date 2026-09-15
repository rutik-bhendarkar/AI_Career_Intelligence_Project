"use client";

import Link from "next/link";
import { useCallback } from "react";
import { GuestModeBanner } from "@/components/guest";
import { Badge, Card, CircularProgress, EmptyState, QueryState } from "@/components/ui";
import { useAuth } from "@/lib/auth-context";
import { dateLabel, percent, titleCase } from "@/lib/format";
import { useGuest } from "@/lib/guest-context";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";

function MetricTile({ title, value, description, tone = "primary" }: { title: string; value: string | number; description: string; tone?: "primary" | "green" | "orange" | "blue" }) {
  return <article className="dashboard-metric group rounded-xl border border-border bg-surface p-4 shadow-panel">
    <div className="flex items-start justify-between gap-3"><p className="text-xs font-semibold text-muted">{title}</p><span className={`dashboard-dot dashboard-dot-${tone}`} aria-hidden="true" /></div>
    <p className="mt-4 text-2xl font-bold tracking-tight">{value}</p>
    <p className="mt-1 text-xs text-muted">{description}</p>
  </article>;
}

export function DashboardPage() {
  const { user } = useAuth();
  const { guestName } = useGuest();
  const load = useCallback(() => Promise.all([careerService.careerHealth(), careerService.careerHistory(), careerService.skillHistory(), careerService.courseHistory(), careerService.roadmaps(), careerService.interviewHistory(), careerService.goals()]).then(([health, predictions, skills, courses, roadmaps, interviews, goals]) => ({ health, predictions, skills, courses, roadmaps, interviews, goals })), []);
  const { data, loading, error, refresh } = useResource(load);
  const prediction = data?.predictions[0];
  const roadmap = data?.roadmaps[0];
  const interview = data?.interviews[0];
  const activeGoals = data?.goals.filter((goal) => goal.status !== "completed") ?? [];
  const firstName = guestName ?? user?.full_name.split(" ")[0] ?? "there";

  return <div className="dashboard-page">
    <GuestModeBanner />
    <div className="mb-7 flex flex-wrap items-end justify-between gap-4"><div><p className="text-xs font-bold uppercase tracking-[0.16em] text-primary">Your workspace</p><h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">{guestName ? "Welcome" : "Welcome back"}, {firstName}! <span aria-hidden="true">👋</span></h1><p className="mt-2 text-sm text-muted">{guestName ? "Let\u0027s build your next career step." : "Let\u0027s build a better future together."}</p></div><Link href="/career" className="rounded-lg border border-border bg-surface px-4 py-2 text-sm font-semibold text-primary shadow-sm hover:bg-surface-muted">Run an analysis</Link></div>
    <QueryState loading={loading} error={error} onRetry={refresh}>{data && <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><MetricTile title="Career Match" value={prediction?.confidence_score != null ? percent(prediction.confidence_score * 100) : "Not available yet"} description={prediction ? prediction.predicted_role : "Complete your first analysis"} tone="primary" /><MetricTile title="Skill Readiness" value={data.skills.length ? percent(data.health.readiness_score) : "Not available yet"} description={data.skills.length ? "Based on your saved skill analysis" : "Complete your first analysis"} tone="green" /><MetricTile title="Recommended Courses" value={data.courses.length || "Not available yet"} description={data.courses.length ? "Saved to your learning history" : "Explore learning recommendations"} tone="orange" /><MetricTile title="Interview Score" value={interview?.overall_score != null ? percent(interview.overall_score) : "Not available yet"} description={interview ? "From your latest practice session" : "Start a practice set"} tone="blue" /></div>
      <div className="grid gap-6 xl:grid-cols-[1.12fr_.88fr]">
        <Card className="dashboard-feature-card"><div className="flex items-start justify-between gap-4"><div><p className="text-xs font-bold uppercase tracking-[0.12em] text-primary">Career path</p><h2 className="mt-2 text-xl font-bold">Your Career Path</h2><p className="mt-1 text-sm text-muted">{prediction ? "Based on your profile and skills" : "Your personalized path will appear here"}</p></div><Link href="/career" className="shrink-0 rounded-md bg-primary px-3 py-2 text-xs font-bold text-primary-foreground hover:opacity-90">View Details</Link></div>{prediction ? <div className="mt-7 rounded-xl bg-primary/5 p-5"><p className="text-xs font-semibold text-muted">Recommended role</p><p className="mt-2 text-2xl font-bold">{prediction.predicted_role}</p><p className="mt-2 text-sm text-muted">Most recent analysis saved {dateLabel(prediction.generated_at)}.</p></div> : <div className="mt-6"><EmptyState title="No career analysis yet" description="Add your experience and skills to receive role recommendations." /></div>}</Card>
        <Card className="dashboard-feature-card"><div className="flex items-start justify-between gap-4"><div><p className="text-xs font-bold uppercase tracking-[0.12em] text-primary">Skill gap overview</p><h2 className="mt-2 text-xl font-bold">Current readiness</h2></div>{data.skills.length ? <CircularProgress value={data.health.readiness_score} /> : <div className="grid h-20 w-20 place-items-center rounded-full border-8 border-border text-xs font-bold text-muted">--</div>}</div>{data.skills.length ? <div className="mt-6 space-y-3"><div className="flex items-center justify-between text-xs"><span className="flex items-center gap-2"><i className="h-2 w-2 rounded-full bg-primary" />Known Skills</span><span className="text-muted">{data.skills.length} recorded</span></div><div className="flex items-center justify-between text-xs"><span className="flex items-center gap-2"><i className="h-2 w-2 rounded-full bg-accent" />Skills to Learn</span><span className="text-muted">{data.health.details.missing_skills ? String(data.health.details.missing_skills) : "See skills analysis"}</span></div></div> : <div className="mt-5"><EmptyState title="No skill analysis yet" description="Analyze your skills to see readiness and gaps." action={<Link href="/skills" className="font-semibold text-primary hover:underline">Analyze Skills</Link>} /></div>}</Card>
      </div>
      <div className="grid gap-6 xl:grid-cols-[1.12fr_.88fr]">
        <Card><div className="flex items-center justify-between gap-4"><div><h2 className="text-lg font-bold">Recommended For You</h2><p className="mt-1 text-sm text-muted">Courses from your recommendation history.</p></div><Link href="/learning" className="text-xs font-bold text-primary hover:underline">View All</Link></div>{data.courses.length ? <ul className="mt-5 grid gap-3 sm:grid-cols-2">{data.courses.slice(0, 4).map((course) => <li key={course.id} className="rounded-lg border border-border bg-surface-muted p-4 transition hover:-translate-y-0.5 hover:shadow-sm"><p className="font-semibold">{course.course_name}</p><p className="mt-1 text-xs text-muted">{course.provider ?? "Provider not available"}</p><Badge className="mt-3">{course.status}</Badge></li>)}</ul> : <EmptyState title="No recommendations yet" description="Generate course recommendations from the Learning page." />}</Card>
        <Card><div className="flex items-center justify-between gap-3"><div><h2 className="text-lg font-bold">Roadmap &amp; Goals</h2><p className="mt-1 text-sm text-muted">Keep your next milestone in view.</p></div><Link href="/roadmap" className="text-xs font-bold text-primary hover:underline">View Roadmap</Link></div>{roadmap ? <div className="mt-5 rounded-lg bg-surface-muted p-4"><p className="font-semibold">{roadmap.title}</p><p className="mt-1 text-sm text-muted">Target: {titleCase(roadmap.target_role)}</p><p className="mt-3 text-xs font-semibold uppercase tracking-[0.1em] text-primary">{titleCase(roadmap.status)}</p></div> : <div className="mt-4"><EmptyState title="No roadmap yet" description="Generate a role-based roadmap to add it here." /></div>}{activeGoals.length > 0 && <p className="mt-4 border-t border-border pt-4 text-xs text-muted">{activeGoals.length} active goal{activeGoals.length === 1 ? "" : "s"} in your account.</p>}</Card>
      </div>
    </div>}</QueryState>
  </div>;
}