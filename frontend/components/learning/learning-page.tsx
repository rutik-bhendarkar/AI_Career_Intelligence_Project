"use client";

import { useCallback, useMemo, useState, type FormEvent } from "react";
import { PageIntro } from "@/components/layout/page-intro";
import { Badge, Button, Card, EmptyState, ErrorState, Input, LoadingState, Select } from "@/components/ui";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";
import type { CourseResult } from "@/types/career";

type CourseFilter = "All" | "Free" | "Paid" | "Beginner" | "Intermediate" | "Advanced";

export function LearningPage() {
  const saved = useResource(useCallback(() => careerService.courseHistory(), []));
  const [results, setResults] = useState<CourseResult[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<CourseFilter>("All");
  const filtered = useMemo(() => results.filter((course) => { const text = `${course.course_title} ${course.course_organization} ${course.course_difficulty} ${course.course_Certificate_type}`.toLowerCase(); const matchesSearch = text.includes(search.toLowerCase()); const matchesFilter = filter === "All" || course.course_difficulty.toLowerCase() === filter.toLowerCase() || (filter === "Free" && course.course_Certificate_type.toLowerCase().includes("free")) || (filter === "Paid" && !course.course_Certificate_type.toLowerCase().includes("free")); return matchesSearch && matchesFilter; }), [filter, results, search]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(undefined);
    try {
      setResults(await careerService.recommendCourses({ target_role: String(form.get("role") ?? "") || undefined, skills: String(form.get("skills") ?? "") || undefined, missing_skills: String(form.get("missing") ?? "") || undefined, desired_difficulty: String(form.get("difficulty") ?? "") || undefined, top_n: 8 }));
      void saved.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Course recommendations could not be loaded.");
    } finally {
      setBusy(false);
    }
  }

  return <>
    <PageIntro eyebrow="Learning Intelligence" title="Recommended Courses" description="Personalized courses to help you grow." />
    <Card className="learning-query-card"><div className="learning-query-heading"><div><p className="section-kicker">Find your next advantage</p><h2 className="section-title">Build a learning queue</h2><p className="section-description">Tell us where you are headed and we&apos;ll query the connected recommendation service.</p></div><span className="learning-spark" aria-hidden="true">✦</span></div><form className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-5" onSubmit={submit}><label className="form-label">Target Role<Input className="mt-1.5" name="role" placeholder="Data Analyst" /></label><label className="form-label">Current Skills<Input className="mt-1.5" name="skills" placeholder="Python, SQL" /></label><label className="form-label">Skills to Improve<Input className="mt-1.5" name="missing" placeholder="Machine learning" /></label><label className="form-label">Difficulty<Select className="mt-1.5" name="difficulty" defaultValue=""><option value="">Any difficulty</option><option>Beginner</option><option>Intermediate</option><option>Advanced</option></Select></label><div className="flex items-end"><Button type="submit" className="w-full" disabled={busy}>{busy ? "Finding courses..." : "Find Courses"}</Button></div></form>{error && <div className="mt-4"><ErrorState description={error} /></div>}</Card>
    <Card className="mt-6"><div className="learning-results-heading"><div><p className="section-kicker">Curated for you</p><h2 className="section-title">Course Library</h2><p className="section-description">Results shown only from your latest real recommendation request.</p></div><Input className="learning-search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search courses" aria-label="Search returned courses" /></div><div className="learning-filters" role="group" aria-label="Course filters">{(["All", "Free", "Paid", "Beginner", "Intermediate", "Advanced"] as CourseFilter[]).map((item) => <button type="button" key={item} className={`learning-filter ${filter === item ? "active" : ""}`} aria-pressed={filter === item} onClick={() => setFilter(item)}>{item}</button>)}</div>{busy ? <LoadingState label="Finding relevant courses" /> : filtered.length ? <div className="course-grid">{filtered.map((course) => <CourseCard key={`${course.course_title}-${course.course_organization}`} course={course} />)}</div> : <EmptyState title={results.length ? "No courses match this filter" : "No course recommendations yet"} description={results.length ? "Try another category or search term." : "Use the filters above to request real course recommendations."} />}</Card>
    <Card className="mt-6"><div className="flex items-center justify-between gap-3"><div><p className="section-kicker">Saved learning</p><h2 className="section-title">Saved Recommendations</h2></div><span className="text-xs text-muted">{saved.data?.length ?? 0} saved</span></div>{saved.loading ? <LoadingState /> : saved.error ? <ErrorState description={saved.error} onRetry={saved.refresh} /> : saved.data?.length ? <ul className="saved-course-grid">{saved.data.map((course) => <li key={course.id} className="saved-course-row"><div><p className="font-semibold">{course.course_name}</p><p className="mt-1 text-xs text-muted">{course.provider ?? "Provider not supplied"}</p></div><Badge>{course.status}</Badge></li>)}</ul> : <EmptyState title="No saved recommendations" description="Course results generated for your account will be listed here." />}</Card>
  </>;
}

function CourseCard({ course }: { course: CourseResult }) {
  return <article className="course-card"><div className="course-icon" aria-hidden="true">▣</div><div className="flex min-w-0 flex-1 flex-col"><div className="flex items-start justify-between gap-3"><h3 className="course-title">{course.course_title}</h3><Badge>{course.course_difficulty || "Unspecified"}</Badge></div><p className="mt-2 text-sm text-muted">{course.course_organization || "Provider not supplied"}</p><div className="course-meta"><span className="course-rating">★ {course.course_rating || "Not supplied"}</span><span>{course.course_Certificate_type || "Course"}</span></div><p className="mt-auto pt-4 text-xs text-muted">Relevance: {Math.round(course.final_score * 100)}%</p></div></article>;
}