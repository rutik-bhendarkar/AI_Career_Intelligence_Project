"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { Badge, Button, Card, EmptyState, ErrorState, FileUpload, Input, LoadingState, ProgressBar, Textarea } from "@/components/ui";
import { percent } from "@/lib/format";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";
import { useAuth } from "@/lib/auth-context";
import { buildApiUrl } from "@/lib/api-config";
import type { CareerPredictionResult, ResumeParsed, SalaryEstimate } from "@/types/career";

type CareerMode = "upload" | "manual";

export function CareerPage() {
  const router = useRouter();
  const { refreshUser } = useAuth();
  const history = useResource(useCallback(() => careerService.careerHistory(), []));
  const [mode, setMode] = useState<CareerMode>("upload");
  const [result, setResult] = useState<CareerPredictionResult>();
  const [busy, setBusy] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const waitController = useRef<AbortController | null>(null);
  useEffect(() => () => waitController.current?.abort(), []);
  const [salaryBusy, setSalaryBusy] = useState(false);
  const [salaryResult, setSalaryResult] = useState<SalaryEstimate>();
  const [error, setError] = useState<string>();
  const [uploaded, setUploaded] = useState<string>();
  const [summary, setSummary] = useState("");
  const [experience, setExperience] = useState("0");
  const [selectedRoles, setSelectedRoles] = useState<string[]>([]);
  const [savingRole, setSavingRole] = useState<string>();

  function resumeContext(parsed: ResumeParsed): void {
    const sections = parsed.sections ?? {};
    const text = parsed.raw_text ?? [parsed.skills?.join(", "), sections.projects, sections.experience, sections.education].filter(Boolean).join("\n");
    setSummary(text);
    const match = String(parsed.experience ?? "").match(/(\d+(?:\.\d+)?)/);
    if (match) setExperience(match[1]);
  }

  async function setTargetRole(role: string) {
    setSavingRole(role); setError(undefined);
    try {
      await careerService.updateProfile({ current_role: role });
      await refreshUser();
      setUploaded(`Target role set to ${role}. Your previous analyses are preserved.`);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Unable to save target role."); }
    finally { setSavingRole(undefined); }
  }

  function toggleCompare(role: string) {
    setSelectedRoles((current) => current.includes(role) ? current.filter((item) => item !== role) : current.length < 3 ? [...current, role] : current);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (waitController.current) return;
    const controller = new AbortController();
    waitController.current = controller;
    const values = new FormData(event.currentTarget);
    setBusy(true);
    setError(undefined);
    try {
      setPreparing(true);
      while (true) {
        const check = await fetch(buildApiUrl('/api/models/readiness'), { signal: controller.signal, cache: 'no-store' });
        const readiness = await check.json();
        if (check.ok && readiness.status === 'ready') break;
        if (readiness.status === 'failed') throw new Error(readiness.message || 'AI model initialization failed.');
        if (check.status !== 503) throw new Error('Could not check AI model readiness.');
        if (controller.signal.aborted) throw new DOMException('Cancelled', 'AbortError');
        await new Promise<void>((resolve, reject) => {
          const abort = () => { clearTimeout(timer); reject(new DOMException('Cancelled', 'AbortError')); };
          const timer = setTimeout(() => { controller.signal.removeEventListener('abort', abort); resolve(); }, 5000);
          controller.signal.addEventListener('abort', abort, { once: true });
        });
      }
      setPreparing(false);
      const response = await careerService.predictCareer({
        text: String(values.get("summary") ?? ""),
        experience_years: Number(values.get("experience")),
        salary_lpa: Number(values.get("salary")),
        top_n: 5,
      });
      setResult(response);
      void history.refresh();
    } catch (reason) {
      if (!(reason instanceof Error && reason.name === 'AbortError')) setError(reason instanceof Error ? reason.message : "Unable to generate a career prediction.");
    } finally {
      waitController.current = null;
      setPreparing(false);
      setBusy(false);
    }
  }

  async function upload(file: File) {
    setError(undefined);
    try {
      const response = await careerService.uploadResume(file);
      resumeContext(response.parsed);
      setMode("manual");
      setUploaded(response.duplicate ? "Resume context loaded from your saved file." : `Resume parsed. Review the prefilled career context before analysis.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Resume upload failed. Please try again.");
    }
  }

  async function predictSalary(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setSalaryBusy(true);
    setError(undefined);
    try {
      const response = await careerService.predictSalary({
        work_year: new Date().getFullYear(),
        experience_level: String(values.get("experience_level")),
        employment_type: "FT",
        job_title: String(values.get("job_title")),
        employee_residence: String(values.get("residence")),
        remote_ratio: Number(values.get("remote_ratio")),
        company_location: String(values.get("location")),
        company_size: String(values.get("company_size")),
      });
      setSalaryResult(response);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Salary prediction failed.");
    } finally {
      setSalaryBusy(false);
    }
  }

  return (
    <>
      <header className="career-page-header">
        <div>
          <p className="career-kicker">Career Intelligence</p>
          <h1 className="career-page-title">Career Analysis</h1>
          <p className="career-page-subtitle">Discover the best career paths based on your profile.</p>
        </div>
      </header>

      <div className="career-layout">
        <Card className="career-input-card">
          <div className="career-card-heading">
            <div>
              <p className="section-kicker">Career fit</p>
              <h2 className="section-title">Build your career context</h2>
              <p className="section-description">Use a resume or describe your experience and skills manually.</p>
            </div>
            <span className="career-spark" aria-hidden="true">✦</span>
          </div>

          <div className="career-tabs" role="tablist" aria-label="Career context input mode">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "upload"}
              className={mode === "upload" ? "career-tab active" : "career-tab"}
              onClick={() => setMode("upload")}
            >
              ↥ Upload Resume
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "manual"}
              className={mode === "manual" ? "career-tab active" : "career-tab"}
              onClick={() => setMode("manual")}
            >
              ✎ Enter Skills Manually
            </button>
          </div>

          {mode === "upload" ? (
            <div className="career-upload-panel">
              <FileUpload onFileChange={upload} />
            </div>
          ) : (
            <div className="career-manual-note">
              <span aria-hidden="true">✎</span>
              <div>
                <p className="font-semibold">Tell us about your experience</p>
                <p className="mt-1 text-xs text-muted">Include projects, tools, responsibilities, and skills below.</p>
              </div>
            </div>
          )}

          {uploaded && (
            <p className="career-status success" role="status">
              {uploaded}
            </p>
          )}

          <form className="career-form" onSubmit={submit}>
            <label className="form-label">
              Experience and skills
              <Textarea
                className="mt-1.5"
                name="summary"
                value={summary}
                onChange={(event) => setSummary(event.target.value)}
                required
                maxLength={20000}
                placeholder="Describe your experience, projects, tools, and skills."
              />
            </label>

            <div className="career-meta-grid">
              <label className="form-label">
                Years of experience
                <Input
                  className="mt-1.5"
                  name="experience"
                  type="number"
                  min="0"
                  max="80"
                  step="0.5"
                  value={experience}
                  onChange={(event) => setExperience(event.target.value)}
                  required
                />
              </label>
              <label className="form-label">
                Expected salary (LPA)
                <Input
                  className="mt-1.5"
                  name="salary"
                  type="number"
                  min="0"
                  max="10000"
                  step="0.1"
                  defaultValue="0"
                  required
                />
              </label>
            </div>

            <Button type="submit" className="career-submit-button" disabled={busy} aria-busy={busy}>
              {busy ? "Analyze Career Fit..." : "Analyze Career Fit"}
              <span aria-hidden="true">→</span>
            </Button>
            {preparing && <div role="status">Preparing AI model <Button type="button" variant="secondary" onClick={() => waitController.current?.abort()}>Cancel waiting</Button></div>}
          </form>

          {error && (
            <div className="mt-4">
              <ErrorState description={error} />
            </div>
          )}
        </Card>

        <Card className="career-results-card">
          <div className="career-card-heading">
            <div>
              <p className="section-kicker">AI recommendations</p>
              <h2 className="section-title">Top Career Matches</h2>
              <p className="section-description">Your returned recommendations, ranked by model confidence.</p>
            </div>
            <span className="status-pill">Live analysis</span>
          </div>

          {busy ? (
            <div className="career-results-state">
              <LoadingState label="Analyzing your career context" />
            </div>
          ) : result ? (
            <div className="career-results-body">
              <div className="career-recommendation">
                <div>
                  <p className="career-detail-label">Top ML prediction</p>
                  <p className="career-top-role">{result.top_role}</p>
                  <p className="mt-1 text-xs text-muted">Confidence estimates class probability, not job readiness or hiring likelihood.</p>
                </div>
                <strong>{percent(result.top_score)}</strong>
              </div>

              <div className="career-match-list">
                {result.predictions.map((prediction) => (
                  <div key={prediction.role} className="career-match-row">
                    <div className="career-match-header">
                      <p className="career-match-name">{prediction.role}</p>
                      <Badge>{prediction.category}</Badge>
                    </div>
                    <ProgressBar className="career-progress" value={prediction.confidence} label={`${percent(prediction.confidence)} match`} />
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Button variant={selectedRoles.includes(prediction.role) ? "secondary" : "ghost"} className="text-xs" onClick={() => toggleCompare(prediction.role)} aria-pressed={selectedRoles.includes(prediction.role)}>
                        {selectedRoles.includes(prediction.role) ? "Added to compare" : "Compare"}
                      </Button>
                      <Button className="text-xs" disabled={savingRole === prediction.role} onClick={() => void setTargetRole(prediction.role)}>
                        {savingRole === prediction.role ? "Saving..." : "Set target role"}
                      </Button>
                      <Button variant="ghost" className="text-xs" onClick={() => router.push("/skills")}>Analyze gaps</Button>
                      <Button variant="ghost" className="text-xs" onClick={() => router.push("/roadmap")}>Roadmap</Button>
                    </div>
                  </div>
                ))}
              </div>
              {selectedRoles.length > 0 && (
                <section className="mt-5 rounded-xl border border-border bg-surface-muted p-4" aria-label="Selected roles comparison">
                  <div className="flex items-center justify-between gap-3"><div><h3 className="font-semibold">Compare selected roles</h3><p className="text-xs text-muted">Up to three roles. Only model confidence is currently comparable.</p></div><Button variant="ghost" className="text-xs" onClick={() => setSelectedRoles([])}>Clear</Button></div>
                  <div className="mt-3 grid gap-2 sm:grid-cols-3">{selectedRoles.map((role) => { const row = result.predictions.find((item) => item.role === role); return <div key={role} className="rounded-lg border border-border bg-surface p-3"><p className="font-semibold text-sm">{role}</p><p className="mt-1 text-xs text-muted">ML confidence</p><p className="text-lg font-bold">{row ? percent(row.confidence) : "N/A"}</p></div>; })}</div>
                </section>
              )}
            </div>
          ) : (
            <div className="career-empty-state">
              <div className="career-empty-icon" aria-hidden="true">✦</div>
              <h3>No career analysis yet</h3>
              <p>Complete your profile and analyze your career fit to see recommendations.</p>
            </div>
          )}
        </Card>
      </div>

      <div className="career-lower-grid">
        <Card className="career-salary-card">
          <div className="career-card-heading compact">
            <div>
              <p className="section-kicker">Financial outlook</p>
              <h2 className="section-title">Salary prediction</h2>
              <p className="section-description">Use the connected salary model for an estimate.</p>
            </div>
          </div>

          <form className="career-salary-form" onSubmit={predictSalary}>
            <Input name="job_title" required placeholder="Job title" aria-label="Job title" />
            <Input name="residence" required maxLength={10} placeholder="Residence (e.g. IN)" aria-label="Residence" />
            <select className="form-select" name="experience_level" defaultValue="MI" aria-label="Experience level">
              <option value="EN">Entry</option>
              <option value="MI">Mid</option>
              <option value="SE">Senior</option>
              <option value="EX">Executive</option>
            </select>
            <Input name="location" required maxLength={10} placeholder="Company location" aria-label="Company location" />
            <Input name="remote_ratio" type="number" min="0" max="100" defaultValue="0" required placeholder="Remote ratio" aria-label="Remote ratio" />
            <select className="form-select" name="company_size" defaultValue="M" aria-label="Company size">
              <option value="S">Small</option>
              <option value="M">Medium</option>
              <option value="L">Large</option>
            </select>
            <Button className="career-salary-button" type="submit" disabled={salaryBusy}>
              {salaryBusy ? "Predicting..." : "Predict Salary"}
            </Button>
          </form>

          {salaryResult != null && (
            <div className="career-salary-result" role="status">
              <span className="career-salary-label">Predicted annual salary</span>
              <strong>${salaryResult.predicted_salary_usd.toLocaleString("en-US")}</strong>
              {salaryResult.estimated_range_usd && <span className="mt-1 text-xs text-muted">Estimated range: ${salaryResult.estimated_range_usd[0].toLocaleString("en-US")} – ${salaryResult.estimated_range_usd[1].toLocaleString("en-US")}</span>}
              <p className="mt-2 text-xs text-muted">{salaryResult.disclaimer}{salaryResult.dataset_period ? ` Dataset period: ${salaryResult.dataset_period}.` : ""}</p>
            </div>
          )}
        </Card>

        <Card className="career-history-card">
          <div className="career-card-heading compact">
            <div>
              <p className="section-kicker">Your activity</p>
              <h2 className="section-title">Saved prediction history</h2>
            </div>
          </div>

          {history.loading ? (
            <div className="career-results-state">
              <LoadingState />
            </div>
          ) : history.error ? (
            <ErrorState description={history.error} onRetry={history.refresh} />
          ) : history.data?.length ? (
            <ul className="career-history-list">
              {history.data.map((item) => (
                <li key={item.id} className="career-history-row">
                  <div className="career-history-top">
                    <p className="career-history-role">{item.predicted_role}</p>
                    <span className="career-history-score">
                      {item.confidence_score != null ? percent(item.confidence_score * 100) : "N/A"}
                    </span>
                  </div>
                  <p className="career-history-meta">
                    {new Date(item.generated_at).toLocaleDateString(undefined, {
                      month: "short",
                      day: "numeric",
                      year: "numeric",
                    })}
                  </p>
                </li>
              ))}
            </ul>
          ) : (
            <div className="career-empty-state small">
              <h3>No saved predictions yet</h3>
              <p>Your completed career analyses will be kept here.</p>
            </div>
          )}
        </Card>
      </div>
    </>
  );
}
