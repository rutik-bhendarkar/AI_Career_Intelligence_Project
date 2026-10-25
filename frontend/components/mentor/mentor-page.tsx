"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { Button, Card, EmptyState, ErrorState, Input, LoadingState, Textarea } from "@/components/ui";
import { PageIntro } from "@/components/layout/page-intro";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";
import type { MentorConversation } from "@/types/career";

const SUGGESTED_QUESTIONS = [
  "Create a learning roadmap for becoming an ML Engineer.",
  "Review my current skills and identify the biggest gaps.",
  "Help me prepare for a Data Analyst interview.",
  "Suggest three practical machine learning portfolio projects.",
];

export function MentorPage() {
  const history = useResource(useCallback(() => careerService.mentorHistory(), []));
  const [conversationId, setConversationId] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [pendingMessage, setPendingMessage] = useState<string>();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const messages = useMemo(() => (history.data ?? []).filter((item) => !conversationId || item.conversation_id === conversationId).slice().reverse(), [history.data, conversationId]);
  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const message = String(form.get("message") ?? "").trim();
    if (!message || busy) return;
    setBusy(true);
    setError(undefined);
    setPendingMessage(message);
    event.currentTarget.reset();
    try {
      const result = await careerService.mentorChat({
        message,
        conversation_id: conversationId,
        target_role: String(form.get("target_role") ?? "") || undefined,
      });
      setConversationId(result.conversation_id);
      setPendingMessage(undefined);
      await history.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Mentor chat failed.");
      setPendingMessage(undefined);
    } finally {
      setBusy(false);
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      const form = event.currentTarget.closest("form");
      if (form) form.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
    }
  }
  return (
    <>
      <PageIntro eyebrow="AI Mentor" title="Career mentor" description="Ask for career guidance using your authenticated conversation history and optional target-role context." />
      <div className="grid gap-6 xl:grid-cols-[.75fr_1.25fr]">
        <Card>
          <h2 className="text-lg font-bold">Start or continue a conversation</h2>
          <div className="mt-4 space-y-3">
            <p className="text-xs font-medium text-muted uppercase tracking-wider">Suggested questions</p>
            <div className="flex flex-wrap gap-2">
              {SUGGESTED_QUESTIONS.map((question, index) => (
                <Button key={index} variant="secondary" className="text-xs text-left w-auto min-w-[200px]" onClick={() => setPendingMessage(question)}>{question}</Button>
              ))}
            </div>
          </div>
          <form className="mt-6 space-y-4" onSubmit={send}>
            <label className="block text-sm font-medium">Target role (optional)
              <Input name="target_role" placeholder="Machine Learning Engineer" />
            </label>
            <label className="block text-sm font-medium">Message
              <Textarea
                name="message"
                required
                maxLength={10000}
                placeholder="What should I focus on next?"
                defaultValue={pendingMessage ?? ""}
                onKeyDown={handleKeyDown}
                className="min-h-[100px]"
              />
            </label>
            <div className="flex items-end gap-2">
              <Button type="submit" disabled={busy} className="w-full">
                {busy ? "Thinking…" : "Ask mentor"}
              </Button>
            </div>
          </form>
          {error && (
            <div className="mt-4">
              <ErrorState
                title="Mentor chat failed"
                description={error}
                onRetry={() => {
                  if (pendingMessage) {
                    setBusy(true);
                    setError(undefined);
                    careerService.mentorChat({
                      message: pendingMessage,
                      conversation_id: conversationId,
                      target_role: undefined,
                    })
                      .then((result) => {
                        setConversationId(result.conversation_id);
                        setPendingMessage(undefined);
                        return history.refresh();
                      })
                      .catch((reason) => {
                        setError(reason instanceof Error ? reason.message : "Mentor chat failed.");
                      })
                      .finally(() => setBusy(false));
                  } else {
                    history.refresh();
                  }
                }}
              />
            </div>
          )}
        </Card>
        <Card>
          <h2 className="text-lg font-bold">Conversation</h2>{history.loading ? <LoadingState label="Loading conversation" /> : history.error ? (
            <ErrorState description={history.error} onRetry={history.refresh} />
          ) : messages.length ? (
            <div className="mt-5 space-y-4">{messages.map((message: MentorConversation) => <article key={message.id} className={`flex flex-col gap-1 rounded-lg p-4 text-sm ${message.role === "assistant" ? "bg-primary/5 border border-primary/10" : "bg-surface-muted border border-border"}`}><p className="mb-1 font-semibold">{message.role === "assistant" ? "AI Mentor" : "You"}</p><p className="whitespace-pre-wrap">{message.content}</p></article>)}
              <div ref={messagesEndRef} />
            </div>
          ) : (
            <EmptyState title="No mentor messages" description="Your messages and replies will appear in this private conversation." />
          )}
        </Card>
      </div>
    </>
  );
}
