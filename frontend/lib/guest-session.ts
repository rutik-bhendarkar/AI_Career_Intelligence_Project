/**
 * Guest / Demo Mode local career session.
 *
 * A temporary, frontend-only identity so the product stays fully demonstrable
 * while the production login flow depends on a database that may be asleep or
 * unavailable. Only a display name and a mode flag are stored - never
 * credentials, tokens, or account data.
 *
 * The real authentication system (JWT, password hashing, backend auth
 * endpoints, user model) is untouched: removing the consumers of this module
 * restores the original login-first flow.
 */

export const GUEST_NAME_KEY = "career_guest_name";
export const GUEST_MODE_KEY = "career_guest_mode";
export const GUEST_MODE_VALUE = "true";
export const GUEST_NAME_MIN_LENGTH = 2;
export const GUEST_NAME_MAX_LENGTH = 50;
export const GUEST_NAME_REQUIRED_MESSAGE = "Please enter your name to continue.";
export const GUEST_FALLBACK_MESSAGE = "Guest Mode supports analysis and exploration. Sign in later to save this permanently.";
export const GUEST_SERVICE_MESSAGE = "The career service is temporarily unavailable. Guest Mode keeps this workspace usable, and the feature will work once the service is back.";

export interface GuestSession {
  name: string;
}

/** localStorage is browser-only; every accessor stays safe during SSR/prerender. */
function guestStorage(): Storage | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

/** Trim the edges and collapse inner whitespace: "  Rutik   B " -> "Rutik B". */
export function normalizeGuestName(value: string): string {
  return value.replace(/\s+/g, " ").trim();
}

/** Friendly, user-visible validation message, or undefined when the name is acceptable. */
export function validateGuestName(value: string): string | undefined {
  const name = normalizeGuestName(value);
  if (!name) return GUEST_NAME_REQUIRED_MESSAGE;
  if (name.length < GUEST_NAME_MIN_LENGTH) return `Please use at least ${GUEST_NAME_MIN_LENGTH} characters for your name.`;
  if (name.length > GUEST_NAME_MAX_LENGTH) return `Please keep your name to ${GUEST_NAME_MAX_LENGTH} characters or fewer.`;
  return undefined;
}

/** The active guest session for this browser, or null when there is none. */
export function readGuestSession(): GuestSession | null {
  const storage = guestStorage();
  if (!storage || storage.getItem(GUEST_MODE_KEY) !== GUEST_MODE_VALUE) return null;
  const name = normalizeGuestName(storage.getItem(GUEST_NAME_KEY) ?? "");
  if (validateGuestName(name)) return null;
  return { name };
}

export function readGuestName(): string | null {
  return readGuestSession()?.name ?? null;
}

export function isGuestSessionActive(): boolean {
  return readGuestSession() !== null;
}

/**
 * Starts (or restarts) the local guest session and returns the stored name.
 * Throws the friendly validation message when the name is not acceptable.
 */
export function startGuestSession(value: string): string {
  const message = validateGuestName(value);
  if (message) throw new Error(message);
  const name = normalizeGuestName(value);
  const storage = guestStorage();
  if (storage) {
    storage.setItem(GUEST_NAME_KEY, name);
    storage.setItem(GUEST_MODE_KEY, GUEST_MODE_VALUE);
  }
  return name;
}

/** Removes only this application's guest keys; other browser storage is left alone. */
export function leaveGuestSession(): void {
  const storage = guestStorage();
  if (!storage) return;
  storage.removeItem(GUEST_NAME_KEY);
  storage.removeItem(GUEST_MODE_KEY);
}

/**
 * Message for a database-backed feature that needs an account the guest does not
 * have. Returns undefined outside an active guest session and for everything that
 * is not an anonymous auth rejection, so real errors keep their own message.
 */
export function guestFallbackMessage(status: number, code: string): string | undefined {
  if (!isGuestSessionActive()) return undefined;
  return status === 401 && code === "not_authenticated" ? GUEST_FALLBACK_MESSAGE : undefined;
}

/**
 * Message for a career service that cannot be reached at all (Railway/MySQL
 * sleeping, timeouts, 5xx). Guests get reassurance instead of a raw failure;
 * everyone else keeps the original wording.
 */
export function guestServiceUnavailableMessage(status: number, code: string): string | undefined {
  if (!isGuestSessionActive()) return undefined;
  return status === 0 || status >= 500 ? GUEST_SERVICE_MESSAGE : undefined;
}

/**
 * Workspace access rule, kept as one pure decision so routing stays reviewable:
 * a signed-in account always qualifies, a guest name only while Guest Mode is
 * allowed. Guests fall back to the start page - never to /login.
 */
export function hasWorkspaceIdentity(hasAccount: boolean, guestName: string | null, allowGuest = true): boolean {
  return hasAccount || (allowGuest && Boolean(guestName));
}