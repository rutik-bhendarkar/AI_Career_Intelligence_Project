"use client";

import { useCallback, useState, type FormEvent } from "react";
import { LeaveGuestModeButton } from "@/components/guest";
import { PageIntro } from "@/components/layout/page-intro";
import { Badge, Button, Card, EmptyState, ErrorState, Input, LoadingState } from "@/components/ui";
import { useAuth } from "@/lib/auth-context";
import { useGuest } from "@/lib/guest-context";
import { useResource } from "@/lib/use-resource";
import { careerService } from "@/services/career-service";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { guestName, isGuest } = useGuest();
  const skills = useResource(useCallback(() => careerService.skillHistory(), []));
  const goals = useResource(useCallback(() => careerService.goals(), []));
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string>();
  const [error, setError] = useState<string>();
  const profile = user?.profile;
  const displayName = guestName ?? user?.full_name ?? "Account";
  const initials = displayName.split(" ").map((part) => part[0]).join("").slice(0, 2).toUpperCase() || "?";

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setBusy(true);
    setError(undefined);
    setMessage(undefined);
    try {
      await careerService.updateProfile({ headline: String(values.get("headline") ?? "") || null, location: String(values.get("location") ?? "") || null, current_role: String(values.get("current_role") ?? "") || null, years_experience: values.get("years_experience") ? Number(values.get("years_experience")) : null, education_level: String(values.get("education_level") ?? "") || null, preferred_roles: String(values.get("preferred_roles") ?? "").split(",").map((item) => item.trim()).filter(Boolean), preferred_locations: String(values.get("preferred_locations") ?? "").split(",").map((item) => item.trim()).filter(Boolean) });
      await refreshUser();
      setMessage("Profile saved successfully.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Profile could not be updated.");
    } finally {
      setBusy(false);
    }
  }

  return <>
    <PageIntro eyebrow={isGuest ? "Guest Mode" : "Account"} title={isGuest ? "Guest Profile" : "My Profile"} description={isGuest ? "This is a local career session - no account, no credentials." : "Manage your personal information."} />
    <Card className="profile-summary-card"><div className="profile-avatar" aria-hidden="true">{initials}</div><div className="min-w-0 flex-1"><p className="section-kicker">{isGuest ? "Guest identity" : "Career identity"}</p><h2 className="mt-1 truncate text-2xl font-bold">{displayName}</h2><p className="mt-1 truncate text-sm text-muted">{isGuest ? "Guest / Demo · Stored locally on this device" : user?.email ?? "Email unavailable"}</p>{profile?.headline && <p className="mt-3 text-sm text-muted">{profile.headline}</p>}</div>{isGuest ? <div className="flex flex-col items-end gap-3"><Badge>Guest Profile</Badge><LeaveGuestModeButton className="h-9 px-3 text-xs" /></div> : <Badge>{user?.is_verified ? "Verified" : "Active account"}</Badge>}</Card>
    <div className="profile-layout mt-6">
      <Card><div className="profile-card-heading"><div><p className="section-kicker">Personal details</p><h2 className="section-title">Profile information</h2><p className="section-description">{isGuest ? "Guest Mode stores these details only in this browser session. Sign in later to save them permanently." : "Keep your career context current for better recommendations."}</p></div><span className="profile-edit-icon" aria-hidden="true">✎</span></div><form className="mt-6 grid gap-4 sm:grid-cols-2" onSubmit={save}><label className="form-label">Full Name<Input className="mt-1.5" value={displayName} disabled /></label>{isGuest ? <label className="form-label">Mode<Input className="mt-1.5" value="Guest / Demo" disabled /></label> : <label className="form-label">Email<Input className="mt-1.5" value={user?.email ?? ""} disabled /></label>}<label className="form-label sm:col-span-2">Headline<Input className="mt-1.5" name="headline" defaultValue={profile?.headline ?? ""} placeholder="Your professional headline" /></label><label className="form-label">Current Role<Input className="mt-1.5" name="current_role" defaultValue={profile?.current_role ?? ""} placeholder="e.g. Product Designer" /></label><label className="form-label">Location<Input className="mt-1.5" name="location" defaultValue={profile?.location ?? ""} placeholder="City, country" /></label><label className="form-label">Years of Experience<Input className="mt-1.5" name="years_experience" type="number" min="0" max="100" step="0.5" defaultValue={profile?.years_experience ?? ""} /></label><label className="form-label">Education<Input className="mt-1.5" name="education_level" defaultValue={profile?.education_level ?? ""} placeholder="e.g. B.Tech" /></label><label className="form-label sm:col-span-2">Career Goals<Input className="mt-1.5" name="preferred_roles" defaultValue={profile?.preferred_roles?.join(", ") ?? ""} placeholder="Separate roles with commas" /></label><label className="form-label sm:col-span-2">Preferred Locations<Input className="mt-1.5" name="preferred_locations" defaultValue={profile?.preferred_locations?.join(", ") ?? ""} placeholder="Separate locations with commas" /></label><div className="sm:col-span-2 flex flex-wrap items-center gap-4 pt-2"><Button type="submit" disabled={busy}>{busy ? "Saving..." : "Save Changes"}</Button>{message && <span className="text-sm text-success" role="status">{message}</span>}{error && <span className="text-sm text-danger" role="alert">{error}</span>}</div></form></Card>
      <div className="space-y-6"><Card><p className="section-kicker">Career snapshot</p><h2 className="section-title">Your context</h2><div className="mt-5 divide-y divide-border"><InfoRow label="Current role" value={profile?.current_role} /><InfoRow label="Education" value={profile?.education_level} /><InfoRow label="Location" value={profile?.location} /><InfoRow label="Experience" value={profile?.years_experience != null ? `${profile.years_experience} years` : undefined} /></div></Card><Card><p className="section-kicker">Workspace activity</p><h2 className="section-title">Your progress</h2>{skills.loading || goals.loading ? <LoadingState /> : <div className="mt-5 grid grid-cols-2 gap-3"><div className="profile-stat"><strong>{skills.data?.length ?? 0}</strong><span>Skills recorded</span></div><div className="profile-stat"><strong>{goals.data?.length ?? 0}</strong><span>Goals created</span></div></div>}{!skills.loading && !goals.loading && !skills.data?.length && !goals.data?.length && <div className="mt-4"><EmptyState title="Your activity will appear here" description="Complete analyses and set goals to build your career snapshot." /></div>}</Card></div>
    </div>
  </>;
}

function InfoRow({ label, value }: { label: string; value?: string | number | null }) {
  return <div className="flex items-center justify-between gap-4 py-3 text-sm"><span className="text-muted">{label}</span><span className="text-right font-semibold">{value || "Not provided"}</span></div>;
}