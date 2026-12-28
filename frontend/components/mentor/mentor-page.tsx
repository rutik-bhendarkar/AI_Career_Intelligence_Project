"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { Button, Card, EmptyState, ErrorState, LoadingState, Textarea } from "@/components/ui";
import { PageIntro } from "@/components/layout/page-intro";
import { useResource } from "@/lib/use-resource";
import { useAuth } from "@/lib/auth-context";
import { careerService } from "@/services/career-service";
import type { MentorConversation } from "@/types/career";

const SUGGESTED_QUESTIONS = [
  "Create a learning roadmap for becoming an ML Engineer.",
  "Review my current skills and identify the biggest gaps.",
  "Help me prepare for a Data Analyst interview.",
  "Suggest three practical machine learning portfolio projects.",
];

type ChatMessage = {
  id: string | number;
  role: "user" | "assistant";
  content: string;
  sent_at?: string;
  conversation_id?: string;
};

let nextOptimisticId = 0;

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (character) => {
    switch (character) {
      case "&": return "&amp;";
      case "<": return "&lt;";
      case ">": return "&gt;";
      case '"': return "&quot;";
      case "'": return "&#39;";
      default: return character;
    }
  });
}

/** Inline formatting for safe, escaped message text: **bold** and `code`. */
function inlineHtml(value: string): string {
  return escapeHtml(value)
    .replace(/\*\*(?=\S)(.*?\S)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}

/** Renders a Gemini reply as paragraphs, bullet/numbered lists, and code blocks. */
function MessageBody({ text }: { text: string }) {
  const lines = text.split("\n");
  const blocks: { type: "paragraph" | "bullets" | "ordered" | "code"; content: string; lang?: string }[] = [];
  let index = 0;
  while (index < lines.length) {
    const line = lines[index];
    const fence = line.match(/^\s*```(\w*)\s*$/);
    if (fence) {
      const codeLines: string[] = [];
      index += 1;
      while (index < lines.length && !/^\s*```\s*$/.test(lines[index])) {
        codeLines.push(lines[index]);
        index += 1;
      }
      index += 1; // skip closing fence
      blocks.push({ type: "code", content: codeLines.join("\n"), lang: fence[1] || undefined });
      continue;
    }
    const paragraph: string[] = [];
    while (index < lines.length && lines[index] !== "" && !/^\s*```/.test(lines[index])) {
      paragraph.push(lines[index]);
      index += 1;
    }
    if (paragraph.length) {
      const bulletItems = paragraph.filter((item) => /^\s*([*•-])\s/.test(item));
      const numberedItems = paragraph.filter((item) => /^\s*\d+\.\s/.test(item));
      if (bulletItems.length === paragraph.length) {
        blocks.push({ type: "bullets", content: paragraph.map((item) => item.replace(/^\s*([*•-])\s*/, "")).join("\n") });
      } else if (numberedItems.length === paragraph.length) {
        blocks.push({ type: "ordered", content: paragraph.map((item) => item.replace(/^\s*\d+\.\s*/, "")).join("\n") });
      } else {
        blocks.push({ type: "paragraph", content: paragraph.join("\n") });
      }
    }
    if (index < lines.length && lines[index] === "") index += 1;
  }
  return (
    <div className="whitespace-pre-wrap break-words text-sm leading-relaxed">
      {blocks.map((block, blockIndex) => {
        if (block.type === "code") {
          return (
            <pre key={blockIndex} className="rounded-lg border border-border bg-surface-muted p-3 text-xs font-mono overflow-x-auto">
              <code>{escapeHtml(block.content)}</code>
            </pre>
          );
        }
        const items = block.content.split("\n").map((item, itemIndex) => (
          <li key={itemIndex} className="my-1" dangerouslySetInnerHTML={{ __html: inlineHtml(item) }} />
        ));
        if (block.type === "bullets") {
          return <ul key={blockIndex} className="list-disc pl-5 space-y-1">{items}</ul>;
        }
        if (block.type === "ordered") {
          return <ol key={blockIndex} className="list-decimal pl-5 space-y-1">{items}</ol>;
        }
        return (
          <p key={blockIndex} className="mb-2" dangerouslySetInnerHTML={{ __html: inlineHtml(block.content).replace(/\n/g, "<br />") }} />
        );
      })}
    </div>
  );
}

function formatSentAt(sent_at: string | undefined): string {
  if (!sent_at) return "";
  return new Date(sent_at).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}
export function MentorPage() {
  const { user } = useAuth();
  const activeRole = user?.profile?.current_role || undefined;

  const [conversationId, setConversationId] = useState<string | undefined>(undefined);
  const [draft, setDraft] = useState("");
  /** Optimistic user message sent to the API but not yet confirmed by history refresh. */
  const [pendingUser, setPendingUser] = useState<{ id: string; content: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | undefined>(undefined);
  const [copiedId, setCopiedId] = useState<string | number | undefined>(undefined);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    setConversationId(user?.id ? window.localStorage.getItem(`mentor.active.${user.id}`) || undefined : undefined);
    setPendingUser(null);
    setDraft("");
  }, [user?.id]);

  const history = useResource(useCallback(() => careerService.mentorHistory(conversationId), [conversationId]));
  const allHistory = useResource(useCallback(() => careerService.mentorHistory(), []));
  const conversations = useMemo(() => {
    const grouped = new Map<string, MentorConversation>();
    for (const message of allHistory.data ?? []) {
      if (!grouped.has(message.conversation_id) && message.role === "user") grouped.set(message.conversation_id, message);
    }
    return [...grouped.values()];
  }, [allHistory.data]);

  const serverMessages = useMemo<ChatMessage[]>(() => {
    const rows = conversationId ? (history.data ?? []).filter((item) => item.conversation_id === conversationId) : [];
    return [...rows]
      .sort((a, b) => String(a.sent_at ?? "").localeCompare(String(b.sent_at ?? "")))
      .map((item) => ({
        id: item.id,
        role: item.role as "user" | "assistant",
        content: item.content,
        sent_at: item.sent_at,
        conversation_id: item.conversation_id,
      }));
  }, [history.data, conversationId]);

  const messages = useMemo<ChatMessage[]>(() => {
    if (!pendingUser) return serverMessages;
    return [...serverMessages, { id: `opt-${pendingUser.id}`, role: "user", content: pendingUser.content }];
  }, [serverMessages, pendingUser]);

  // Keep the latest message visible as the conversation grows.
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ block: "end", behavior: "smooth" });
  }, [messages, busy]);

  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  const startNewChat = useCallback(() => {
    abortRef.current?.abort();
    setConversationId(undefined);
    if (user?.id) window.localStorage.removeItem(`mentor.active.${user.id}`);
    setPendingUser(null);
    setDraft("");
    setError(undefined);
    setBusy(false);
    abortRef.current = null;
  }, [user?.id]);

  const stop = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  const send = useCallback(
    async (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();
      if (busy || !draft.trim()) return;
      const message = draft.trim();
      setDraft("");
      setError(undefined);

      const controller = new AbortController();
      abortRef.current = controller;
      setPendingUser({ id: String(++nextOptimisticId), content: message });
      setBusy(true);
      textareaRef.current?.focus();

      try {
        const result = await careerService.mentorChat(
          { message, conversation_id: conversationId, target_role: activeRole },
          { signal: controller.signal }
        );
        if (controller.signal.aborted) return;
        setConversationId(result.conversation_id);
        if (user?.id) window.localStorage.setItem(`mentor.active.${user.id}`, result.conversation_id);
        void allHistory.refresh();
        await history.refresh();
      } catch (reason) {
        if (abortRef.current === controller) setDraft((current) => current || message);
        if (controller.signal.aborted) {
          // User-initiated stop: keep the user message visible and clear the busy state.
          setBusy(false);
          return;
        }
        setPendingUser(null);
        setError(reason instanceof Error ? reason.message : "Mentor chat failed.");
      } finally {
        if (abortRef.current === controller) {
          setPendingUser(null);
          setBusy(false);
          abortRef.current = null;
        }
      }
    },
    [busy, draft, conversationId, activeRole, history, allHistory, user?.id]
  );

  const handleKeyDown = useCallback(
    (event: KeyboardEvent<HTMLTextAreaElement>) => {
      if (event.key === "Enter" && !event.shiftKey && !busy) {
        event.preventDefault();
        const form = event.currentTarget.closest("form");
        if (form) form.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
      }
    },
    [busy]
  );

  const copyReply = useCallback(
    async (text: string, id: string | number) => {
      try {
        await navigator.clipboard.writeText(text);
        setCopiedId(id);
        setTimeout(() => {
          if (copiedId === id) setCopiedId(undefined);
        }, 1500);
      } catch {
        // Clipboard access is unavailable in this context.
      }
    },
    [copiedId]
  );

  const welcome = !history.loading && !error && messages.length === 0;

  return (
    <>
      <PageIntro
        eyebrow="AI Mentor"
        title="AI Career Mentor"
        description="Your personal AI guide for career growth."
        action={
          <div className="flex flex-col sm:flex-row gap-3 sm:items-end sm:justify-end">
            {activeRole ? (
              <span className="rounded-full border border-border bg-surface-muted px-3 py-1 text-xs font-medium text-foreground">
                Active role: {activeRole}
              </span>
            ) : (
              <span className="rounded-full border border-border bg-surface-muted px-3 py-1 text-xs font-medium text-muted">
                No active role set
              </span>
            )}
            <Button variant="ghost" onClick={startNewChat} aria-label="Start a new conversation">
              New chat
            </Button>
          </div>
        }
      />
      <div className="grid gap-4 lg:grid-cols-[15rem_minmax(0,1fr)]">
        <aside className="rounded-xl border border-border bg-surface p-3" aria-label="Conversation history">
          <h2 className="mb-3 font-semibold">Recent conversations</h2>
          {allHistory.error && <ErrorState description={allHistory.error} onRetry={allHistory.refresh} />}
          {!allHistory.loading && !allHistory.error && conversations.length === 0 && <p className="text-sm text-muted">No saved conversations yet.</p>}
          <div className="flex flex-col gap-2">{conversations.map((item) => <Button key={item.conversation_id} variant={conversationId === item.conversation_id ? "secondary" : "ghost"} onClick={() => { setConversationId(item.conversation_id); if (user?.id) window.localStorage.setItem(`mentor.active.${user.id}`, item.conversation_id); setPendingUser(null); setError(undefined); }} disabled={busy} aria-pressed={conversationId === item.conversation_id}>{item.content.slice(0, 60)}</Button>)}</div>
        </aside>
        <div className="flex min-w-0 flex-col gap-3">
        <div className="flex-1 min-h-0 overflow-y-auto flex flex-col gap-3 py-2">
          {history.loading ? (
            <div className="flex flex-col items-center justify-center pt-10">
              <LoadingState label="Loading conversation" />
            </div>
          ) : welcome ? (
            <EmptyState
              title="New conversation"
              description="Ask anything about your career — interviews, skills, roadmaps, or your next move."
              action={
                <div className="flex flex-wrap gap-2">
                  <span className="mr-2 text-xs font-medium text-muted">Try:</span>
                  {SUGGESTED_QUESTIONS.map((question, index) => (
                    <Button
                      key={index}
                      variant="secondary"
                      className="text-xs text-left"
                      onClick={() => {
                        setDraft(question);
                        textareaRef.current?.focus();
                      }}
                    >
                      {question}
                    </Button>
                  ))}
                </div>
              }
            />
          ) : (
            <>
              {messages.map((message) => {
                const assistant = message.role === "assistant";
                return (
                  <div
                    key={message.id}
                    className={`flex flex-col gap-1 ${assistant ? "justify-start" : "justify-end"}`}
                  >
                    <span
                      className={`text-[10px] font-bold uppercase tracking-wider ${
                        assistant ? "text-accent" : "text-muted/70"
                      }`}
                    >
                      {assistant ? "AI Mentor" : "You"}
                    </span>
                    <div className={`relative ${assistant ? "justify-start" : "justify-end"}`}>
                      <div className={`inline-block rounded-2xl px-4 py-3 text-sm shadow-sm max-w-[85%] ${
                        assistant
                          ? "border border-border bg-surface-muted"
                          : "bg-primary text-primary-foreground"
                      }`}>
                        <MessageBody text={message.content} />
                      </div>
                      {assistant && (
                        <button
                          type="button"
                          aria-label="Copy response"
                          title="Copy response"
                          onClick={() => copyReply(message.content, message.id)}
                          className={`absolute top-2 right-2 rounded-lg px-2 py-1 text-xs opacity-0 transition-opacity group-hover:opacity-100 ${
                            copiedId === message.id ? "bg-accent text-primary-foreground" : "text-muted bg-surface"
                          }`}
                        >
                          {copiedId === message.id ? "Copied!" : "Copy"}
                        </button>
                      )}
                      </div>
                      {message.sent_at && (
                        <time className="text-[11px] text-muted">{formatSentAt(message.sent_at)}</time>
                      )}
                    </div>
                );
              })}
              <div ref={messagesEndRef} />
            </>
          )}
        </div>
        <Card className="border-t border-border p-3 pt-4">
          <form onSubmit={send} className="flex flex-col sm:flex-row gap-3">
            <div className="flex-1 min-w-0">
              <Textarea
                ref={textareaRef}
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask anything about your career..."
                disabled={busy}
                className="min-h-[96px] max-h-[150px] overflow-y-auto resize-none"
                aria-label="Message"
              />
              <p className="mt-1 text-[11px] text-muted">
                {busy ? "Gemini is responding…" : "Press Enter to send · Shift+Enter for a new line."}
              </p>
            </div>
            <div className="flex items-end gap-2 shrink-0">
              {busy ? (
                <Button variant="danger" onClick={stop} aria-label="Stop generating the response">
                  Stop
                </Button>
              ) : (
                <Button type="submit" disabled={!draft.trim()} aria-label="Send message">
                  Send
                  <svg
                    className="ml-2 h-4 w-4"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M5 12h14" />
                    <path d="M12 5l7 7-7 7" />
                  </svg>
                </Button>
              )}
            </div>
          </form>
          {error && (
            <div className="mt-3">
              <ErrorState title="Mentor chat failed" description={error} />
            </div>
          )}
        </Card>
        </div>
      </div>
    </>
  );
}
