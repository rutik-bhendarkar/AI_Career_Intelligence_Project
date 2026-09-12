"use client";

import { useCallback, useState, type FormEvent } from "react";
import { PageIntro } from "@/components/layout/page-intro";
import { Badge, Button, Card, CircularProgress, EmptyState, ErrorState, Input, LoadingState, ProgressBar, Textarea } from "@/components/ui";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";
import type { SkillAnalysisResult } from "@/types/career";

export function SkillsPage() {
  const history = useResource(useCallback(() => careerService.skillHistory(), []));
  const [result, setResult] = useState<SkillAnalysisResult>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(undefined);
    try {
      const analysis = await careerService.analyzeSkills({ target_role: String(form.get("role") ?? ""), skills: String(form.get("skills") ?? "") });
      setResult(analysis);
      void history.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Skill analysis failed.");
    } finally {
      setBusy(false);
    }
  }

  const skillRows = result ? result.role_requirements.slice(0, 8).map((skill) => ({ name: skill.skill, value: result.matched_skills.includes(skill.skill) ? 100 : 0 })) : history.data?.slice(0, 8).map((skill) => ({ name: skill.skill_name, value: skill.proficiency_score ?? 0 }));

  return <>
    <PageIntro eyebrow="Skills Intelligence" title="Skill Analysis" description="Identify your strengths and skill gaps." />
    <div className="skills-layout">
      <Card className="skills-readiness-card"><div className="skills-card-heading"><div><p className="section-kicker">Your profile signal</p><h2 className="section-title">Overall Skill Readiness</h2><p className="section-description">A clear view of how your skills align with the selected role.</p></div><span className="skills-spark" aria-hidden="true">✦</span></div>{busy ? <LoadingState label="Comparing your skills" /> : result ? <div className="skills-readiness-body"><CircularProgress value={result.readiness_score} label="Overall readiness" size={136} /><div className="skills-legend"><LegendRow color="strong" label="Strong Skills" detail={`${result.matched_skills.length} matched`} /><LegendRow color="moderate" label="Moderate Skills" detail={`${result.user_skills.length} provided`} /><LegendRow color="improve" label="Skills to Improve" detail={`${result.missing_skills.length} gaps`} /></div></div> : <EmptyState title="No skill analysis yet" description="Complete your career analysis to see skill readiness." />}</Card>
      <Card><div className="skills-card-heading"><div><p className="section-kicker">Run analysis</p><h2 className="section-title">Analyze your skills</h2><p className="section-description">Compare your current skills with a target role.</p></div></div><form className="mt-5 space-y-4" onSubmit={submit}><label className="form-label">Target Role<Input className="mt-1.5" name="role" required placeholder="e.g. Data Scientist" /></label><label className="form-label">Your Skills<Textarea className="mt-1.5" name="skills" required placeholder="Python, SQL, data visualization" /></label><Button type="submit" disabled={busy}>{busy ? "Analyzing..." : "Analyze Skills"}<span aria-hidden="true"> →</span></Button></form>{error && <div className="mt-4"><ErrorState description={error} /></div>}</Card>
    </div>
    <div className="mt-6 grid gap-6 xl:grid-cols-[1.1fr_.9fr]"><Card><div className="skills-card-heading"><div><p className="section-kicker">Breakdown</p><h2 className="section-title">Skill Breakdown</h2><p className="section-description">Proficiency signals from your latest analysis or saved skill records.</p></div></div>{skillRows?.length ? <div className="mt-6 space-y-5">{skillRows.map((skill) => <div key={skill.name} className="skill-breakdown-row"><ProgressBar label={skill.name} value={skill.value} /><p className="text-xs font-bold text-primary">{Math.round(skill.value)}%</p></div>)}</div> : <div className="mt-5"><EmptyState title="No skill data yet" description="Run a skill analysis to populate your breakdown." /></div>}</Card><Card><p className="section-kicker">Next steps</p><h2 className="section-title">Recommended Next Skills</h2><p className="section-description">Priority gaps returned by the skill analysis service.</p>{result?.priority_missing_skills.length ? <div className="mt-5 flex flex-wrap gap-2">{result.priority_missing_skills.map((gap) => <Badge key={gap.missing_skill}>{gap.missing_skill}</Badge>)}</div> : <div className="mt-5"><EmptyState title="No recommendations yet" description="Complete an analysis to see skills worth prioritizing." /></div>}</Card></div>
    <Card className="mt-6"><div className="flex items-center justify-between gap-3"><div><p className="section-kicker">Saved context</p><h2 className="section-title">Saved Skill Records</h2></div><span className="text-xs text-muted">{history.data?.length ?? 0} records</span></div>{history.loading ? <LoadingState /> : history.error ? <ErrorState description={history.error} onRetry={history.refresh} /> : history.data?.length ? <div className="mt-5 flex flex-wrap gap-2">{history.data.map((skill) => <Badge key={skill.id}>{skill.skill_name}</Badge>)}</div> : <EmptyState title="No saved skills" description="Skill records from completed analyses appear here." />}</Card>
  </>;
}

function LegendRow({ color, label, detail }: { color: "strong" | "moderate" | "improve"; label: string; detail: string }) {
  return <div className="skills-legend-row"><span className={`legend-dot ${color}`} aria-hidden="true" /><span className="font-semibold">{label}</span><span className="ml-auto text-xs text-muted">{detail}</span></div>;
}