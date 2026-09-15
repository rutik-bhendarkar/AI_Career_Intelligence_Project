"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { AiBrandIcon } from "@/components/ui/ai-brand-icon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/field";
import { ErrorState } from "@/components/ui/states";
import { CareerVisual } from "@/components/auth/auth-card";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { useGuest } from "@/lib/guest-context";
import { GUEST_NAME_MAX_LENGTH, validateGuestName } from "@/lib/guest-session";

/**
 * Guest / Demo Mode entry point: a single name field, no email, password, OTP or
 * account. Works even when the API or database is unavailable because the
 * session is created locally in this browser.
 */
export function StartJourneyPage() {
  const router = useRouter();
  const { startGuest } = useGuest();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const name = String(new FormData(event.currentTarget).get("guest_name") ?? "");
    const message = validateGuestName(name);
    if (message) {
      setError(message);
      return;
    }
    setError(undefined);
    setBusy(true);
    try {
      startGuest(name);
      router.replace("/dashboard");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Please enter your name to continue.");
      setBusy(false);
    }
  }

  return <main className="auth-page">
    <section className="auth-panel">
      <div className="auth-form-wrap">
        <div className="auth-topbar"><Link href="/" className="auth-brand"><span className="auth-brand-mark"><AiBrandIcon size={18} /></span><span>AI Career Intel</span></Link><ThemeToggle /></div>
        <div className="auth-form-content">
          <div className="mb-7"><p className="auth-kicker">Personalized career intelligence</p><h1 className="auth-heading">Start Your Career Journey</h1><p className="auth-description">Get personalized career insights, skill recommendations, learning guidance, and interview preparation in one place.</p></div>
          {error && <div className="mb-4"><ErrorState title="We just need your name" description={error} /></div>}
          <form className="space-y-4" onSubmit={submit} noValidate>
            <label className="auth-label" htmlFor="guest-name">What should we call you?<Input id="guest-name" className="auth-input mt-1.5" name="guest_name" placeholder="Enter your name" autoComplete="given-name" maxLength={GUEST_NAME_MAX_LENGTH} autoFocus /></label>
            <Button type="submit" className="auth-submit mt-2 w-full" disabled={busy}>{busy ? "Starting…" : "Start My Career Journey"}</Button>
          </form>
          <p className="auth-hint">No account required &bull; Start in seconds</p>
          <div className="auth-guest-block">
            <p className="auth-guest-copy"><strong>Guest Mode</strong> keeps this career session in your browser. Nothing is uploaded to an account.</p>
            <Link href="/login" className="auth-guest-button">Already have an account? Sign in</Link>
          </div>
        </div>
      </div>
    </section>
    <CareerVisual lines={["Personalized career intelligence", "without the complexity."]} badge="✦ Your local career session" />
  </main>;
}