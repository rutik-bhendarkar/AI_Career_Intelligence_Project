/**
 * Guest / Demo Mode tests (run with `npm test`).
 *
 * Covers the temporary frontend-only career session: name validation, the exact
 * localStorage contract, refresh/reopen behaviour, "leave guest mode", the route
 * protection rule (guests go to /start, never /login), graceful API fallbacks
 * when the backend/database is unavailable, and proof that the existing
 * authentication implementation (frontend login page + backend auth endpoints,
 * password hashing, JWT helpers, user model) is still intact.
 */
import assert from "node:assert/strict";
import { test, mock } from "node:test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

process.env.NEXT_PUBLIC_API_URL = "https://api.example.com";

const frontendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoRoot = path.resolve(frontendDir, "..");

const {
  GUEST_NAME_KEY,
  GUEST_MODE_KEY,
  GUEST_MODE_VALUE,
  GUEST_FALLBACK_MESSAGE,
  GUEST_SERVICE_MESSAGE,
  GUEST_NAME_REQUIRED_MESSAGE,
  hasWorkspaceIdentity,
  isGuestSessionActive,
  leaveGuestSession,
  normalizeGuestName,
  readGuestSession,
  startGuestSession,
  validateGuestName,
  guestFallbackMessage,
  guestServiceUnavailableMessage,
} = await import("@/lib/guest-session");
const { ApiError, apiClient } = await import("@/services/api-client");
const { careerService } = await import("@/services/career-service");

function memoryStorage() {
  const store = new Map();
  return {
    getItem: (key) => (store.has(key) ? store.get(key) : null),
    setItem: (key, value) => { store.set(key, String(value)); },
    removeItem: (key) => { store.delete(key); },
    keys: () => [...store.keys()],
  };
}

function installBrowser() {
  const localStorage = memoryStorage();
  const sessionStorage = memoryStorage();
  globalThis.window = { localStorage, sessionStorage };
  return { localStorage, sessionStorage };
}

function jsonResponse(body, { status = 200 } = {}) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function readFile(relativePath) {
  return fs.readFileSync(path.join(repoRoot, relativePath), "utf8");
}

test("guest name validation trims, collapses and rejects empty/short/long input", () => {
  assert.equal(normalizeGuestName("  Rutik   Bhendarkar  "), "Rutik Bhendarkar");
  assert.equal(validateGuestName("   "), GUEST_NAME_REQUIRED_MESSAGE);
  assert.equal(validateGuestName(""), GUEST_NAME_REQUIRED_MESSAGE);
  assert.match(validateGuestName("R"), /at least 2 characters/);
  assert.match(validateGuestName("x".repeat(51)), /50 characters or fewer/);
  assert.equal(validateGuestName("  Ru  "), undefined);
  assert.equal(validateGuestName("Rutik"), undefined);
});

test("starting a guest session stores only the guest name and mode flag", () => {
  const { localStorage } = installBrowser();
  try {
    const stored = startGuestSession("  Rutik  ");
    assert.equal(stored, "Rutik");
    assert.equal(localStorage.getItem(GUEST_NAME_KEY), "Rutik");
    assert.equal(localStorage.getItem(GUEST_MODE_KEY), GUEST_MODE_VALUE);
    // Nothing credential-like is ever written, and no token is created.
    assert.deepEqual(localStorage.keys().sort(), [GUEST_MODE_KEY, GUEST_NAME_KEY].sort());
    assert.equal(JSON.stringify(localStorage.keys()).toLowerCase().includes("token"), false);
    assert.throws(() => startGuestSession("   "), new RegExp(GUEST_NAME_REQUIRED_MESSAGE));
  } finally {
    delete globalThis.window;
  }
});

test("guest session survives a refresh and ignores a half-written session", () => {
  const { localStorage } = installBrowser();
  try {
    startGuestSession("Rutik");
    // Refresh: the module is stateless, so a re-read must restore the same session.
    assert.deepEqual(readGuestSession(), { name: "Rutik" });
    assert.equal(isGuestSessionActive(), true);

    // A name without the mode flag, or a mode flag without a valid name, is not a session.
    localStorage.removeItem(GUEST_MODE_KEY);
    assert.equal(readGuestSession(), null);
    localStorage.setItem(GUEST_MODE_KEY, GUEST_MODE_VALUE);
    localStorage.removeItem(GUEST_NAME_KEY);
    assert.equal(readGuestSession(), null);
    localStorage.setItem(GUEST_NAME_KEY, " ");
    assert.equal(readGuestSession(), null);
  } finally {
    delete globalThis.window;
  }
});

test("leaving guest mode removes only this app's guest keys", () => {
  const { localStorage } = installBrowser();
  try {
    localStorage.setItem("ai-career.theme", "dark");
    localStorage.setItem("some-other-app:token", "keep-me");
    startGuestSession("Rutik");
    leaveGuestSession();
    assert.equal(localStorage.getItem(GUEST_NAME_KEY), null);
    assert.equal(localStorage.getItem(GUEST_MODE_KEY), null);
    assert.equal(localStorage.getItem("ai-career.theme"), "dark");
    assert.equal(localStorage.getItem("some-other-app:token"), "keep-me");
    assert.equal(isGuestSessionActive(), false);
  } finally {
    delete globalThis.window;
  }
});

test("workspace access needs a guest name and never sends guests to /login", () => {
  // CASE 1 / CASE 2 - the pure routing rule behind ProtectedRoute.
  assert.equal(hasWorkspaceIdentity(false, null), false);
  assert.equal(hasWorkspaceIdentity(false, "Rutik"), true);
  assert.equal(hasWorkspaceIdentity(true, null), true);
  // The signed-in path can still be forced back on for a future restoration.
  assert.equal(hasWorkspaceIdentity(false, "Rutik", false), false);

  const protectedRoute = readFile("frontend/components/auth/protected-route.tsx");
  assert.match(protectedRoute, /redirectTo = "\/start"/);
  assert.doesNotMatch(protectedRoute, /redirectTo = "\/login"/);
  assert.match(protectedRoute, /allowGuest = true/);

  // Every workspace route is wrapped once in the shared layout, so no page is public.
  const workspaceLayout = readFile("frontend/app/(workspace)/layout.tsx");
  assert.match(workspaceLayout, /<ProtectedRoute>/);
  assert.doesNotMatch(workspaceLayout, /allowGuest=\{false\}/);
});

test("guest-aware API failures keep status/code and use friendly Guest Mode wording", async () => {
  const { localStorage } = installBrowser();
  try {
    // Outside Guest Mode nothing is rewritten.
    assert.equal(guestFallbackMessage(401, "not_authenticated"), undefined);
    assert.equal(guestServiceUnavailableMessage(503, "service_unavailable"), undefined);

    startGuestSession("Rutik");
    assert.equal(guestFallbackMessage(401, "not_authenticated"), GUEST_FALLBACK_MESSAGE);
    assert.equal(guestFallbackMessage(401, "invalid_credentials"), undefined);
    assert.equal(guestServiceUnavailableMessage(503, "service_unavailable"), GUEST_SERVICE_MESSAGE);
    assert.equal(guestServiceUnavailableMessage(0, "network_error"), GUEST_SERVICE_MESSAGE);
    assert.equal(guestServiceUnavailableMessage(404, "not_found"), undefined);

    // A database-backed read that needs an account, reached anonymously.
    mock.method(globalThis, "fetch", async () => jsonResponse({ error: { code: "not_authenticated", message: "Authentication is required." } }, { status: 401 }));
    const authFailure = await careerService.careerHistory().catch((reason) => reason);
    assert.ok(authFailure instanceof ApiError);
    assert.equal(authFailure.status, 401);
    assert.equal(authFailure.code, "not_authenticated");
    assert.equal(authFailure.message, GUEST_FALLBACK_MESSAGE);

    // A sleeping/unavailable Railway + MySQL: reassurance instead of a crash.
    mock.restoreAll();
    mock.method(globalThis, "fetch", async () => jsonResponse({ error: { code: "service_unavailable", message: "Database unavailable." } }, { status: 503 }));
    const outage = await careerService.careerHistory().catch((reason) => reason);
    assert.equal(outage.message, GUEST_SERVICE_MESSAGE);

    mock.restoreAll();
    mock.method(globalThis, "fetch", async () => { throw new TypeError("fetch failed"); });
    const offline = await careerService.careerHistory().catch((reason) => reason);
    assert.equal(offline.code, "network_error");
    assert.equal(offline.message, GUEST_SERVICE_MESSAGE);

    // A signed-in token keeps the original backend wording.
    mock.restoreAll();
    localStorage.removeItem(GUEST_MODE_KEY);
    localStorage.removeItem(GUEST_NAME_KEY);
    localStorage.setItem("ai-career.access-token", "token-123");
    mock.method(globalThis, "fetch", async () => jsonResponse({ error: { code: "not_authenticated", message: "Authentication is required." } }, { status: 401 }));
    const signedInFailure = await careerService.careerHistory().catch((reason) => reason);
    assert.equal(signedInFailure.message, "Authentication is required.");
  } finally {
    mock.restoreAll();
    delete globalThis.window;
  }
});

test("guest requests carry no credentials and never call /login or /signup", async () => {
  installBrowser();
  const seen = [];
  mock.method(globalThis, "fetch", async (url, init) => {
    seen.push({ url: String(url), authorization: new Headers(init?.headers).get("Authorization"), body: init?.body });
    return jsonResponse({ overall_readiness: 62 });
  });
  try {
    startGuestSession("Rutik");
    await apiClient("/api/career-health");
    assert.equal(seen[0].authorization, null);
    assert.equal(seen[0].url, "https://api.example.com/api/career-health");
    assert.equal(seen.some((request) => /\/api\/auth\/(login|register)/.test(request.url)), false);

    // CASE 7 - name entry itself is a local action with no network dependency.
    const requestsBefore = seen.length;
    const stored = startGuestSession("Rutik");
    assert.equal(stored, "Rutik");
    assert.equal(seen.length, requestsBefore);
  } finally {
    mock.restoreAll();
    delete globalThis.window;
  }
});

test("start page asks for a name only, and the existing login flow is still available", () => {
  const startPage = readFile("frontend/components/guest/start-journey-page.tsx");
  assert.match(startPage, /Start Your Career Journey/);
  assert.match(startPage, /What should we call you\?/);
  assert.match(startPage, /placeholder="Enter your name"/);
  assert.match(startPage, /Start My Career Journey/);
  assert.match(startPage, /No account required/);
  // The rendered form carries a single name field: no email, password, OTP or "remember me".
  const startForm = startPage.slice(startPage.indexOf("<form"), startPage.indexOf("</form>"));
  assert.match(startForm, /name="guest_name"/);
  assert.doesNotMatch(startForm, /type="(email|password)"/i);
  assert.doesNotMatch(startForm, /name="(email|password|otp|remember)"/i);
  assert.doesNotMatch(startForm, /remember me|one-time|verification code/i);
  assert.ok(fs.existsSync(path.join(frontendDir, "app/start/page.tsx")));

  // CASE 6 - the login page still exists with a working "Continue as Guest" option.
  const loginPage = readFile("frontend/app/login/page.tsx");
  assert.match(loginPage, /AuthCard mode="login"/);
  const authCard = readFile("frontend/components/auth/auth-card.tsx");
  assert.match(authCard, /Continue as Guest/);
  assert.match(authCard, /href="\/start"/);
  // Guest Mode is described as local, never as a secure account or cloud profile.
  assert.doesNotMatch(authCard, /secure account|cloud account|cross-device/i);
});

test("backend authentication code is untouched by Guest Mode", () => {
  const router = readFile("backend/app/api/router.py");
  assert.match(router, /@router\.post\("\/auth\/register"/);
  assert.match(router, /@router\.post\("\/auth\/login"/);
  assert.match(router, /@router\.get\("\/auth\/me"/);
  assert.match(router, /@router\.post\("\/auth\/logout"/);

  const security = readFile("backend/app/utils/security.py");
  assert.match(security, /def hash_password/);
  assert.match(security, /def verify_password/);
  assert.match(security, /def create_access_token/);

  const deps = readFile("backend/app/api/deps.py");
  assert.match(deps, /def get_current_user/);

  const userModel = readFile("backend/app/models/user.py");
  assert.match(userModel, /class User/);
  assert.match(userModel, /password_hash/);
});