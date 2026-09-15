"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/field";
import { ErrorState } from "@/components/ui/states";
import { AiBrandIcon } from "@/components/ui/ai-brand-icon";
import { useAuth } from "@/lib/auth-context";
import { loginErrorMessage } from "@/lib/auth-helpers";
import { authService } from "@/services/auth-service";

function PasswordToggle({ visible, onToggle, label }: { visible: boolean; onToggle: () => void; label: string }) {
  return <button type="button" className="auth-password-toggle" onClick={onToggle} aria-label={`${visible ? "Hide" : "Show"} ${label}`} title={`${visible ? "Hide" : "Show"} ${label}`}>
    {visible ? "◉" : "◌"}
  </button>;
}

function SocialButtons({ verb }: { verb: "continue with" | "sign up with" }) {
  return <div className="auth-social-block">
    <div className="auth-divider"><span>or {verb}</span></div>
    <div className="grid grid-cols-2 gap-3">
      <button type="button" className="auth-social-button"><span className="font-bold text-[#4285f4]">G</span> Google</button>
      <button type="button" className="auth-social-button"><span className="font-bold">◉</span> GitHub</button>
    </div>
  </div>;
}

/**
 * Shared auth/start artwork. `lines` and `badge` let the Guest Mode start page
 * reuse the exact same visual language without duplicating it.
 */
export function CareerVisual({ signUp = false, lines, badge = "✦ Your next chapter starts here" }: { signUp?: boolean; lines?: readonly [string, string] | readonly string[]; badge?: string }) {
  const copy = lines ?? (signUp ? ["Build Skills.", "Build Dreams."] : ["Same You.", "A Brighter Future."]);
  return <aside className="auth-visual" aria-label="Career journey illustration">
    <div className="auth-visual-glow" />
    <div className="auth-stars" aria-hidden="true">✦　·　✧　·　✦</div>
    <div className="auth-mountain auth-mountain-back" />
    <div className="auth-mountain auth-mountain-mid" />
    <div className="auth-mountain auth-mountain-front" />
    <div className="auth-path" aria-hidden="true" />
    <div className="auth-visual-copy"><p>{copy[0]}</p><p>{copy[1]}</p></div>
    <div className="auth-visual-badge">{badge}</div>
  </aside>;
}

export function AuthCard({ mode }: { mode: "login" | "signup" }) {
  const router = useRouter();
  const { login } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const signUp = mode === "signup";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(undefined);
    const form = event.currentTarget;
    const values = new FormData(form);
    const email = String(values.get("email") ?? "").trim().toLowerCase();
    const password = String(values.get("password") ?? "");
    try {
      if (signUp) {
        if (password !== String(values.get("confirm_password") ?? "")) throw new Error("Passwords do not match.");
        if (!values.get("terms")) throw new Error("Please accept the terms to create an account.");
        await authService.register({ full_name: String(values.get("full_name") ?? "").trim(), email, password });
        router.push("/login?registered=1");
      } else {
        await login({ email, password }, values.get("remember") === "on");
        router.replace("/dashboard");
      }
    } catch (reason) {
      setError(loginErrorMessage(reason));
    } finally {
      setBusy(false);
    }
  }

  return <main className="auth-page">
    <section className="auth-panel">
      <div className="auth-form-wrap">
        <div className="auth-topbar"><Link href="/" className="auth-brand"><span className="auth-brand-mark"><AiBrandIcon size={18} /></span><span>AI Career Intel</span></Link></div>
        <div className="auth-form-content">
          <div className="mb-7"><p className="auth-kicker">{signUp ? "Your career, reimagined" : "Welcome back"}</p><h1 className="auth-heading">{signUp ? "Create Your Account" : "Welcome Back"}</h1><p className="auth-description">{signUp ? "Start your AI-powered career journey" : "Login to continue your career journey"}</p></div>
          {error && <div className="mb-4"><ErrorState title="Authentication failed" description={error} /></div>}
          <form className="space-y-4" onSubmit={submit}>
            {signUp && <label className="auth-label">Full Name<Input className="auth-input mt-1.5" name="full_name" placeholder="Enter your full name" autoComplete="name" required maxLength={150} /></label>}
            <label className="auth-label">Email<Input className="auth-input mt-1.5" name="email" type="email" placeholder="you@example.com" autoComplete="email" required /></label>
            <label className="auth-label">Password<div className="relative mt-1.5"><Input className="auth-input pr-11" name="password" type={showPassword ? "text" : "password"} placeholder={signUp ? "Create a password" : "Enter your password"} autoComplete={signUp ? "new-password" : "current-password"} minLength={8} required /><PasswordToggle visible={showPassword} onToggle={() => setShowPassword((value) => !value)} label="password" /></div></label>
            {signUp && <label className="auth-label">Confirm Password<div className="relative mt-1.5"><Input className="auth-input pr-11" name="confirm_password" type={showConfirm ? "text" : "password"} placeholder="Confirm your password" autoComplete="new-password" minLength={8} required /><PasswordToggle visible={showConfirm} onToggle={() => setShowConfirm((value) => !value)} label="confirm password" /></div></label>}
            {signUp ? <label className="auth-check"><input name="terms" type="checkbox" required /> <span>I agree to the <button type="button" className="font-semibold text-primary hover:underline">Terms &amp; Conditions</button></span></label> : <div className="flex items-center justify-between gap-3"><label className="auth-check"><input name="remember" type="checkbox" defaultChecked /> <span>Remember me</span></label><button type="button" className="text-xs font-semibold text-primary hover:underline">Forgot password?</button></div>}
            <Button type="submit" className="auth-submit mt-2 w-full" disabled={busy}>{busy ? "Please wait" : signUp ? "Create Account" : "Login"}</Button>
          </form>
          <SocialButtons verb={signUp ? "sign up with" : "continue with"} />
          <p className="auth-switch">{signUp ? "Already have an account?" : "Don't have an account?"} <Link href={signUp ? "/login" : "/signup"}>{signUp ? "Login" : "Create account"}</Link></p>
          <div className="auth-guest-block">
            <p className="auth-guest-copy">Prefer not to create an account? <strong>Guest Mode</strong> is a local career session: no email, no password, stored only in this browser.</p>
            <Link href="/start" className="auth-guest-button">Continue as Guest</Link>
          </div>
        </div>
      </div>
    </section>
    <CareerVisual signUp={signUp} />
  </main>;
}