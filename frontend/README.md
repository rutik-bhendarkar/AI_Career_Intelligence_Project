# AI Career Intelligence frontend

This is the Next.js application shell. It uses Tailwind design tokens and one light/dark component system, with session-aware auth infrastructure already wired to the existing backend contracts.

## Setup

1. Copy `.env.example` to `.env.local`.
2. Set `NEXT_PUBLIC_API_URL` to the deployed API origin (without a trailing slash).
3. Run `npm install`, then `npm run dev`.

Checks: `npm run lint`, `npm run typecheck`, and `npm run build`.

## Guest / Demo Mode (temporary)

The production login flow depends on Railway MySQL, which can be asleep or unavailable, so the workspace can also be entered through a **local career session**:

`/` (landing) → **Start Your Career Journey** (`/start`) → enter a name → `/dashboard`

- Only a display name and a mode flag are stored, under `career_guest_name` and `career_guest_mode`. Never tokens, credentials, or account data.
- `lib/guest-session.ts` holds all localStorage access behind SSR-safe accessors; `lib/guest-context.tsx` is the single source of truth for the session.
- `components/auth/protected-route.tsx` grants workspace access to an account **or** a guest name, and sends guests to `/start` (never `/login`).
- "Leave Guest Mode" (dashboard banner, user menu, profile) removes only those two keys and returns to `/start`.

The existing authentication system is untouched and stays available: `/login` and `/signup` still work and offer a "Continue as Guest" entry point, and the FastAPI `/api/auth/*` endpoints, password hashing, JWT helpers, and the user model are unchanged. To require accounts again, pass `allowGuest={false}` to `ProtectedRoute`.
