"use client";

import { useCallback, useState, type FormEvent } from "react";
import { Badge, Button, Card, EmptyState, ErrorState, FileUpload, Input, LoadingState, ProgressBar, Textarea } from "@/components/ui";
import { percent } from "@/lib/format";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";
import type { CareerPredictionResult } from "@/types/career";

type CareerMode = "upload" | "manual";

export function CareerPage() {
  const history = useResource(useCallback(() => careerService.careerHistory(), []));
  const [mode, setMode] = useState<CareerMode>("upload");
  const [result, setResult] = useState<CareerPredictionResult>();
  const [busy, setBusy] = useState(false);
  const [salaryBusy, setSalaryBusy] = useState(false);
  const [salaryResult, setSalaryResult] = useState<number>();
  const [error, setError] = useState<string>();
  const [uploaded, setUploaded] = useState<string>();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setBusy(true);
    setError(undefined);
    try {
      const response = await careerService.predictCareer({
        text: String(values.get("summary") ?? ""),
        experience_years: Number(values.get("experience")),
        salary_lpa: Number(values.get("salary")),
        top_n: 3,
      });
      setResult(response);
      void history.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to generate a career prediction.");
    } finally {
      setBusy(false);
    }
  }

  async function upload(file: File) {
    setError(undefined);
    try {
      const response = await careerService.uploadResume(file);
      setUploaded(response.duplicate ? `This resume is already in your resume history.` : `Selected: ${file.name}`);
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
      setSalaryResult(response.predicted_salary_usd);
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
                  defaultValue="0"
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
                  <p className="career-detail-label">Recommended role</p>
                  <p className="career-top-role">{result.top_role}</p>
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
                  </div>
                ))}
              </div>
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
              <strong>${salaryResult.toLocaleString("en-US")}</strong>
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
