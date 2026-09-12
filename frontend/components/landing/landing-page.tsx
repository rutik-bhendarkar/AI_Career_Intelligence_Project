"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import heroArtwork from "../../../docs/Landing Page right side.png";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Button } from "@/components/ui/button";
import { AiBrandIcon } from "@/components/ui/ai-brand-icon";

type IconName = "target" | "chart" | "book" | "file" | "users" | "brain" | "briefcase" | "spark";

function Icon({ name, size = 22 }: { name: IconName; size?: number }) {
  const paths: Record<IconName, string> = {
    target: "M12 3a9 9 0 1 0 9 9M12 7a5 5 0 1 0 5 5M12 12l5-5",
    chart: "M4 19V9m5 10V5m5 14v-7m5 7V3",
    book: "M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5m0-16v16",
    file: "M6 3h9l4 4v14H6zM15 3v5h4M9 13h6m-6 4h6",
    users: "M16 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20m6-9a3 3 0 1 0 0-6 3 3 0 0 0 0 6m5-5a3 3 0 0 1 4 5m-1 9v-1.5a4 4 0 0 0-2-3.5",
    brain: "M9 4a3 3 0 0 0-3 3v1a3 3 0 0 0 0 6v1a3 3 0 0 0 3 3m6-14a3 3 0 0 1 3 3v1a3 3 0 0 1 0 6v1a3 3 0 0 1-3 3M9 4v16m6-16v16M9 8h6m-6 4h6m-6 4h6",
    briefcase: "M4 7h16v13H4zM8 7V4h8v3m-12 5h16m-9 0v2h2v-2",
    spark: "m12 3 1.4 5.6L19 10l-5.6 1.4L12 17l-1.4-5.6L5 10l5.6-1.4zM19 17l.6 2.4L22 20l-2.4.6L19 23l-.6-2.4L16 20l2.4-.6z",
  };
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]} /></svg>;
}

const features: Array<{ icon: IconName; title: string; description: string }> = [
  { icon: "target", title: "Career Analysis", description: "Discover suitable career paths for your strengths and ambitions." },
  { icon: "chart", title: "Skill Gap Analysis", description: "Identify strengths and the skills that unlock your next role." },
  { icon: "book", title: "Personalized Learning", description: "Get relevant courses that fit your goals and current level." },
  { icon: "file", title: "Resume Feedback", description: "Improve your resume with focused, actionable AI feedback." },
  { icon: "users", title: "Interview Preparation", description: "Practice with thoughtful prompts and build your confidence." },
];

export function LandingPage() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [demoOpen, setDemoOpen] = useState(false);
  const closeMenu = () => setMenuOpen(false);

  return (
    <main className="landing-page">
      <nav className="landing-nav" aria-label="Main navigation">
        <Link href="/" className="landing-brand" onClick={closeMenu}><span className="brand-mark"><AiBrandIcon size={25} /></span><span>AI Career Intel</span></Link>
        <div className={`landing-nav-links ${menuOpen ? "is-open" : ""}`}>
          {[["Home", "#top"], ["Features", "#features"], ["About", "#about"], ["Pricing", "#pricing"], ["Contact", "#contact"]].map(([label, href]) => <a key={label} href={href} onClick={closeMenu} className={label === "Home" ? "active" : ""}>{label}</a>)}
          <div className="landing-mobile-actions"><ThemeToggle /><Link href="/login" onClick={closeMenu}>Login</Link><Link href="/signup" className="landing-nav-cta" onClick={closeMenu}>Get Started</Link></div>
        </div>
        <div className="landing-nav-actions"><ThemeToggle /><Link href="/login" className="landing-login">Login</Link><Link href="/signup" className="landing-nav-cta">Get Started</Link></div>
        <button type="button" className="landing-menu-button" aria-label="Toggle navigation menu" aria-expanded={menuOpen} onClick={() => setMenuOpen((open) => !open)}><span /><span /><span /></button>
      </nav>

      <section id="top" className="landing-hero section-wrap">
        <div className="hero-copy">
          <p className="eyebrow"><Icon name="spark" size={17} /> Your AI Career Companion</p>
          <h1>Build a Smarter<br /><span>Career with AI</span></h1>
          <p className="hero-description">Get personalized career guidance, skill analysis, course recommendations, resume feedback and more, all in one place.</p>
          <div className="hero-actions"><Link href="/signup"><Button className="landing-primary-button">Get Started <span aria-hidden="true">&#8594;</span></Button></Link><Button variant="secondary" className="landing-demo-button" onClick={() => setDemoOpen(true)}><span className="play-icon" aria-hidden="true">&#9654;</span> Watch Demo</Button></div>
          <div className="social-proof"><div className="avatar-stack" aria-hidden="true"><span>AM</span><span>JD</span><span>SK</span><span>RL</span><span>+</span></div><div><p>Join <strong>50,000+</strong> learners</p><p className="rating"><span>★★★★★</span> <strong>4.8/5</strong> from 10,000+ reviews</p></div></div>
        </div>

        <div className="journey-art" aria-label="Illustration of an AI-guided career journey" role="img">
          <div className="hero-visual-shell">
            <Image
              src={heroArtwork}
              alt="AI-guided career journey illustration"
              className="hero-visual-image"
              priority
              sizes="(max-width: 760px) 100vw, (max-width: 1280px) 52vw, 640px"
            />
          </div>
        </div>
      </section>

      <section className="stats-bar section-wrap" aria-label="AI Career Intel highlights">{[["users", "50K+", "Active Users"], ["spark", "95%", "User Satisfaction"], ["briefcase", "100+", "Career Paths"], ["brain", "AI", "Powered Guidance"]].map(([icon, value, label]) => <div className="stat-item" key={label}><span className="stat-icon"><Icon name={icon as IconName} /></span><div><strong>{value}</strong><span>{label}</span></div></div>)}</section>

      <section className="trusted section-wrap"><p>Trusted by learners building what comes next</p><div className="trusted-names"><span>Google</span><span>Microsoft</span><span>amazon</span><span>TATA</span><span>Infosys</span><span>accenture</span><span>Deloitte.</span><span>IBM</span></div></section>

      <section id="features" className="features-section section-wrap"><div className="section-heading"><p className="eyebrow">One focused workspace</p><h2>Everything you need to move forward.</h2><p>Turn uncertainty into a practical next step with guidance built around your goals.</p></div><div className="feature-grid">{features.map((feature) => <article className="feature-card" key={feature.title}><span className="feature-icon"><Icon name={feature.icon} /></span><h3>{feature.title}</h3><p>{feature.description}</p></article>)}</div></section>

      <section id="about" className="about-section section-wrap"><div className="about-panel"><div><p className="eyebrow">A clearer way forward</p><h2>Your career is a journey. Make every step count.</h2></div><p>AI Career Intel brings career discovery, skill building, and preparation into one calm, connected experience. Start with where you are and leave with a plan you can act on.</p></div></section>

      <section id="pricing" className="pricing-section section-wrap"><div className="section-heading"><p className="eyebrow">Simple by design</p><h2>Start building your future today.</h2><p>Explore the workspace at your own pace. No payment details required.</p></div><div className="pricing-panel"><div><span className="price-kicker">AI Career Intel</span><h3>Personal career clarity</h3><p>Guidance, analysis, learning and preparation in one place.</p></div><Link href="/signup"><Button className="landing-primary-button">Get Started <span aria-hidden="true">&#8594;</span></Button></Link></div></section>

      <section id="contact" className="contact-section section-wrap"><div><p className="eyebrow">Have a question?</p><h2>Let&apos;s make your next step clearer.</h2></div><form className="contact-form" onSubmit={(event) => event.preventDefault()}><label><span>Your email</span><input type="email" placeholder="you@example.com" aria-label="Your email" required /></label><Button type="submit">Get in touch <span aria-hidden="true">&#8594;</span></Button></form></section>

      <section className="final-cta section-wrap"><p className="eyebrow"><Icon name="spark" size={16} /> Your next chapter starts here</p><h2>Build Your Future with AI</h2><Link href="/signup"><Button className="landing-primary-button">Get Started <span aria-hidden="true">&#8594;</span></Button></Link></section>
      <footer className="landing-footer section-wrap"><Link href="/" className="landing-brand"><span className="brand-mark"><AiBrandIcon size={22} /></span><span>AI Career Intel</span></Link><div className="footer-links"><a href="#top">Home</a><a href="#features">Features</a><a href="#about">About</a><a href="#pricing">Pricing</a><a href="#contact">Contact</a><Link href="/login">Login</Link><Link href="/signup">Get Started</Link></div><div className="footer-meta"><div className="footer-social"><a href="https://github.com/rutik-bhendarkar" target="_blank" rel="noopener noreferrer" aria-label="GitHub"><svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.18-3.37-1.18-.46-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.61.07-.61 1 .07 1.53 1.03 1.53 1.03.9 1.53 2.35 1.09 2.92.83.09-.65.35-1.09.64-1.34-2.22-.25-4.56-1.11-4.56-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.64 0 0 .84-.27 2.75 1.02A9.56 9.56 0 0 1 12 7.99c.85 0 1.71.11 2.51.34 1.91-1.29 2.75-1.02 2.75-1.02.55 1.37.2 2.39.1 2.64.64.7 1.03 1.59 1.03 2.68 0 3.84-2.35 4.69-4.58 4.94.36.31.68.92.68 1.85v2.61c0 .26.18.57.69.47A10 10 0 0 0 12 2Z" /></svg><span>GitHub</span></a><a href="https://www.linkedin.com/in/rutik-bhendarkar-41888a297/" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn"><svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M5.2 3.5A2.2 2.2 0 1 1 5.2 7.9a2.2 2.2 0 0 1 0-4.4ZM3.3 9.5h3.8V21H3.3V9.5Zm6.1 0h3.6v1.57h.05c.5-.95 1.73-1.95 3.57-1.95 3.82 0 4.53 2.51 4.53 5.78V21h-3.8v-5.4c0-1.29-.02-2.95-1.8-2.95-1.8 0-2.08 1.4-2.08 2.85V21H9.4V9.5Z" /></svg><span>LinkedIn</span></a></div><p>© 2026 AI Career Intel. All rights reserved.</p></div></footer>

      {demoOpen && <div className="demo-backdrop" role="presentation" onClick={() => setDemoOpen(false)}><div className="demo-dialog" role="dialog" aria-modal="true" aria-labelledby="demo-title" onClick={(event) => event.stopPropagation()}><button type="button" className="dialog-close" aria-label="Close demo" onClick={() => setDemoOpen(false)}>×</button><span className="demo-play"><span aria-hidden="true">&#9654;</span></span><p className="eyebrow">A quick look inside</p><h2 id="demo-title">Your next step, made clearer.</h2><p>Start with your goals, explore the possibilities, and let AI Career Intel help you turn a big question into an actionable plan.</p><Link href="/signup" onClick={() => setDemoOpen(false)}><Button className="landing-primary-button">Explore the workspace <span aria-hidden="true">&#8594;</span></Button></Link></div></div>}
    </main>
  );
}