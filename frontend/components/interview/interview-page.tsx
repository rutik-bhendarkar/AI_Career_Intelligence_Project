"use client";

import { useCallback, useState, type FormEvent } from "react";
import { PageIntro } from "@/components/layout/page-intro";
import { Badge, Button, Card, EmptyState, ErrorState, Input, LoadingState, Textarea } from "@/components/ui";
import { dateLabel } from "@/lib/format";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";
import { ApiError } from "@/services/api-client";
import type { InterviewEvaluation, InterviewPack, InterviewQuestion } from "@/types/career";

type InterviewState = { answer: string; evaluation?: InterviewEvaluation };

function questionText(question: InterviewQuestion): string {
  return question.question_text ?? question.question;
}

export function InterviewPage() {
  const history = useResource(useCallback(() => careerService.interviewHistory(), []));
  const [pack, setPack] = useState<InterviewPack>();
  const [currentIndex, setCurrentIndex] = useState(0);
  const [responses, setResponses] = useState<Record<number, InterviewState>>({});
  const [busy, setBusy] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState<string>();

  async function generate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(undefined);
    setResponses({});
    setCurrentIndex(0);
    try {
      setPack(await careerService.interviewQuestions({
        target_role: String(form.get("role") ?? ""),
        skills: String(form.get("skills") ?? "") || undefined,
      }));
      void history.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Practice questions could not be generated.");
    } finally {
      setBusy(false);
    }
  }

  function updateAnswer(questionId: number, answer: string) {
    setResponses((current) => ({ ...current, [questionId]: { ...current[questionId], answer } }));
  }

  async function evaluateAnswer() {
    const question = pack?.questions[currentIndex];
    if (!question?.id || !pack) return;
    const answer = responses[question.id]?.answer.trim() ?? "";
    if (!answer) {
      setError("Please enter an answer before evaluating.");
      return;
    }
    setEvaluating(true);
    setError(undefined);
    try {
      const evaluation = await careerService.evaluateInterview({ session_id: pack.session_id, question_id: question.id, answer_text: answer });
      setResponses((current) => ({ ...current, [question.id as number]: { answer, evaluation } }));
    } catch (reason) {
      setError(reason instanceof ApiError && reason.status === 503 ? "Answer evaluation is temporarily unavailable. Please try again." : reason instanceof Error && reason.message ? reason.message : "Answer evaluation is temporarily unavailable. Please try again.");
    } finally {
      setEvaluating(false);
    }
  }

  const questions = pack?.questions ?? [];
  const question = questions[currentIndex];
  const response = question?.id ? responses[question.id] : undefined;
  const evaluated = questions.filter((item) => item.id != null && responses[item.id]?.evaluation);
  const averageScore = evaluated.length ? evaluated.reduce((sum, item) => sum + (responses[item.id as number]?.evaluation?.score ?? 0), 0) / evaluated.length : undefined;
  const complete = questions.length > 0 && evaluated.length === questions.length;

  return <>
    <PageIntro eyebrow="Interview" title="Interview preparation" description="Generate private practice questions, answer them one at a time, and review real AI coaching." />
    <div className="grid gap-6 xl:grid-cols-[.8fr_1.2fr]">
      <Card>
        <h2 className="text-lg font-bold">Generate questions</h2>
        <form className="mt-5 space-y-4" onSubmit={generate}>
          <label className="block text-sm font-medium">Target role<Input className="mt-1.5" name="role" required placeholder="Data Analyst" /></label>
          <label className="block text-sm font-medium">Skills (optional)<Textarea className="mt-1.5" name="skills" placeholder="SQL, Python, dashboards" /></label>
          <Button type="submit" disabled={busy || evaluating}>{busy ? "Generating" : "Generate practice set"}</Button>
        </form>
        {error && <div className="mt-4"><ErrorState description={error} /></div>}
      </Card>

      <Card>
        <div className="flex items-center justify-between gap-3"><h2 className="text-lg font-bold">Practice answer</h2>{question && <span className="text-sm text-muted">Question {currentIndex + 1} of {questions.length}</span>}</div>
        {busy ? <LoadingState label="Generating questions" /> : question?.id ? <div className="mt-5">
          <div className="flex flex-wrap gap-2"><Badge>{question.category}</Badge><Badge>{question.difficulty}</Badge></div>
          <p className="mt-4 font-semibold">{questionText(question)}</p>
          <label className="mt-5 block text-sm font-medium">Your answer<Textarea value={response?.answer ?? ""} onChange={(event) => updateAnswer(question.id as number, event.target.value)} className="mt-1.5" placeholder="Structure your response with context, actions, and outcomes." disabled={evaluating} /></label>
          <div className="mt-4 flex flex-wrap gap-3"><Button type="button" onClick={() => void evaluateAnswer()} disabled={evaluating || !response?.answer.trim()}>{evaluating ? "Evaluating..." : response?.evaluation ? "Re-evaluate Answer" : "Evaluate Answer"}</Button>{response?.evaluation && <span className="self-center text-sm font-medium text-success">Answer evaluated</span>}</div>
          {response?.evaluation && <EvaluationCard evaluation={response.evaluation} />}
          <p className="mt-4 rounded-lg bg-surface-muted p-4 text-sm text-muted"><strong className="text-foreground">Answer guidance: </strong>{question.expected_answer_hint ?? "The current API did not return a guidance note."}</p>
          <div className="mt-5 flex items-center justify-between gap-3 border-t border-border pt-4"><Button type="button" variant="secondary" disabled={currentIndex === 0} onClick={() => setCurrentIndex((index) => Math.max(0, index - 1))}>Previous</Button><Button type="button" disabled={currentIndex === questions.length - 1 && !complete} onClick={() => setCurrentIndex((index) => Math.min(questions.length - 1, index + 1))}>{currentIndex === questions.length - 1 ? "View Results" : "Next Question"}</Button></div>
        </div> : <EmptyState title="No question set yet" description="Generate questions to start a practice response." />}
      </Card>
    </div>

    <Card className="mt-6"><h2 className="font-bold">Generated question set</h2>{questions.length ? <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{questions.map((item, index) => { const itemResponse = item.id ? responses[item.id] : undefined; const state = itemResponse?.evaluation ? "Evaluated" : itemResponse?.answer.trim() ? "Answered" : "Unanswered"; return <button type="button" key={item.id ?? `${item.question}-${index}`} onClick={() => setCurrentIndex(index)} className={`rounded-lg border p-4 text-left ${index === currentIndex ? "border-primary bg-primary/5" : "border-border"}`}><div className="flex items-center justify-between gap-2"><span className="font-bold">{index + 1}</span><span className="text-xs text-muted">{state}</span></div><p className="mt-2 line-clamp-3 text-sm font-medium">{questionText(item)}</p></button>; })}</div> : <EmptyState title="Question history starts here" description="The active generated set will appear after you run the form." />}</Card>

    {complete && <Card className="mt-6"><h2 className="font-bold">Interview Complete</h2><div className="mt-4 grid gap-4 sm:grid-cols-3"><div><p className="text-sm text-muted">Questions</p><p className="text-2xl font-bold">{questions.length}</p></div><div><p className="text-sm text-muted">Evaluated</p><p className="text-2xl font-bold">{evaluated.length}</p></div><div><p className="text-sm text-muted">Average score</p><p className="text-2xl font-bold">{averageScore?.toFixed(1)}%</p></div></div></Card>}

    <Card className="mt-6"><h2 className="font-bold">Interview history</h2>{history.loading ? <LoadingState /> : history.error ? <ErrorState description={history.error} onRetry={history.refresh} /> : history.data?.length ? <ul className="mt-4 grid gap-3 md:grid-cols-2">{history.data.map((session) => <li key={session.id} className="rounded-lg border border-border p-4"><p className="font-semibold">{session.target_role}</p><p className="mt-1 text-sm text-muted">Started {dateLabel(session.started_at)}</p>{session.overall_score != null && <p className="mt-2 text-sm text-muted">Score: {session.overall_score.toFixed(1)}</p>}</li>)}</ul> : <EmptyState title="No interview history" description="Generated sessions are stored in your account history." />}</Card>
  </>;
}

function EvaluationCard({ evaluation }: { evaluation: InterviewEvaluation }) {
  return <div className="mt-5 rounded-lg border border-border bg-surface-muted p-4"><div className="flex items-center justify-between gap-3"><h3 className="font-bold">Answer Evaluation</h3><strong className="text-lg text-primary">{evaluation.score.toFixed(1)}%</strong></div>{evaluation.feedback && <p className="mt-3 text-sm text-muted">{evaluation.feedback}</p>}{evaluation.strengths.length > 0 && <FeedbackList title="Strengths" items={evaluation.strengths} />}{evaluation.improvements.length > 0 && <FeedbackList title="Needs improvement" items={evaluation.improvements} />}{evaluation.suggested_improvement && <div className="mt-4"><p className="text-sm font-semibold">Suggested improvement</p><p className="mt-1 text-sm text-muted">{evaluation.suggested_improvement}</p></div>}{evaluation.stronger_response && <div className="mt-4"><p className="text-sm font-semibold">Example of a stronger response</p><p className="mt-1 text-sm text-muted">{evaluation.stronger_response}</p></div>}</div>;
}

function FeedbackList({ title, items }: { title: string; items: string[] }) {
  return <div className="mt-4"><p className="text-sm font-semibold">{title}</p><ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-muted">{items.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}</ul></div>;
}
