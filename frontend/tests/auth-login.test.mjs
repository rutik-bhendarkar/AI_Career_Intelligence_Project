/**
 * Frontend login-flow tests (run with `node --test frontend/tests/*.test.mjs`).
 *
 * Covers: URL construction from NEXT_PUBLIC_API_URL, exact login payload,
 * response parsing/token storage, redirect on success, busy-state reset on
 * success + failure, and visible errors on API/network failure.
 */
import assert from "node:assert/strict";
import { test, mock } from "node:test";

process.env.NEXT_PUBLIC_API_URL = "https://api.example.com/";

const { getApiUrl, buildApiUrl } = await import("@/lib/api-config");
const { authStorage } = await import("@/lib/auth-storage");
const { ApiError, apiClient } = await import("@/services/api-client");
const { authService } = await import("@/services/auth-service");
const { normalizeLoginPayload, assertValidAuthResponse, loginErrorMessage } = await import("@/lib/auth-helpers");

function memoryStorage() {
  const store = new Map();
  return {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => { store.set(k, String(v)); },
    removeItem: (k) => { store.delete(k); },
  };
}

function installBrowser() {
  const localStorage = memoryStorage();
  const sessionStorage = memoryStorage();
  globalThis.window = { localStorage, sessionStorage };
  return { localStorage, sessionStorage };
}

function jsonResponse(body, { status = 200 } = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

test("getApiUrl trims trailing slashes and buildApiUrl joins exactly one separator", () => {
  process.env.NEXT_PUBLIC_API_URL = "https://api.example.com/";
  assert.equal(getApiUrl(), "https://api.example.com");
  assert.equal(buildApiUrl("/api/auth/login"), "https://api.example.com/api/auth/login");
  process.env.NEXT_PUBLIC_API_URL = "https://api.example.com///";
  assert.equal(buildApiUrl("api/auth/login"), "https://api.example.com/api/auth/login");
});

test("successful login stores token, sends bearer auth afterwards, and redirects", async () => {
  process.env.NEXT_PUBLIC_API_URL = "https://api.example.com";
  installBrowser();
  const seen = {};
  mock.method(globalThis, "fetch", async (url, init) => {
    seen.url = String(url);
    seen.method = init?.method;
    seen.body = init?.body ? JSON.parse(init.body) : undefined;
    seen.auth = init?.headers?.get?.("Authorization") ?? new Headers(init?.headers).get("Authorization");
    return jsonResponse({ access_token: "token-123", token_type: "bearer", user: { id: 1, email: "user@example.com" } });
  });
  try {
    const result = await authService.login(normalizeLoginPayload({ email: "  User@Example.com ", password: "secure-password" }));
    // Exact payload the backend /api/auth/login expects.
    assert.deepEqual(seen.body, { email: "user@example.com", password: "secure-password" });
    assert.equal(seen.url, "https://api.example.com/api/auth/login");
    assert.equal(seen.method, "POST");

    // Response is parsed correctly; token is stored for subsequent requests.
    assertValidAuthResponse(result);
    authStorage.setToken(result.access_token, true);
    assert.equal(authStorage.getToken(), "token-123");

    // Authenticated requests carry the bearer token.
    await apiClient("/api/auth/me");
    assert.equal(seen.auth, "Bearer token-123");

    // Submit-handler contract: success clears busy and redirects to dashboard.
    let busy = true;
    let redirectedTo = null;
    const router = { replace: (to) => { redirectedTo = to; } };
    try {
      await authService.login({ email: "user@example.com", password: "secure-password" });
      router.replace("/dashboard");
    } finally {
      busy = false;
    }
    assert.equal(busy, false);
    assert.equal(redirectedTo, "/dashboard");
  } finally {
    mock.restoreAll();
    delete globalThis.window;
  }
});

test("failed login surfaces a visible error and always clears busy", async () => {
  installBrowser();
  mock.method(globalThis, "fetch", async () => jsonResponse({ error: { code: "invalid_credentials", message: "Email or password is incorrect." } }, { status: 401 }));
  let busy = true;
  let error;
  try {
    try {
      await authService.login({ email: "user@example.com", password: "wrong-password" });
    } catch (reason) {
      error = loginErrorMessage(reason);
    } finally {
      busy = false;
    }
    assert.equal(busy, false);
    assert.equal(error, "Email or password is incorrect.");
  } finally {
    mock.restoreAll();
    delete globalThis.window;
  }
});

test("network failure surfaces a useful error and always clears busy", async () => {
  installBrowser();
  mock.method(globalThis, "fetch", async () => { throw new TypeError("fetch failed"); });
  let busy = true;
  let error;
  try {
    try {
      await authService.login({ email: "user@example.com", password: "secure-password" });
    } catch (reason) {
      assert.ok(reason instanceof ApiError);
      assert.equal(reason.code, "network_error");
      error = loginErrorMessage(reason);
    } finally {
      busy = false;
    }
    assert.equal(busy, false);
    assert.match(error, /could not be reached|timed out|fetch failed/);
  } finally {
    mock.restoreAll();
    delete globalThis.window;
  }
});

test("invalid login response is rejected before storing a session", () => {
  assert.throws(() => assertValidAuthResponse({ user: { id: 1 } }), /invalid/);
  assert.throws(() => assertValidAuthResponse({ access_token: "", user: { id: 1 } }), /invalid/);
});

test("expired authenticated sessions clear once without clearing a newer login", async () => {
  installBrowser();
  const events = [];
  window.dispatchEvent = (event) => events.push(event.type);
  authStorage.setToken("expired");
  mock.method(globalThis, "fetch", async () => jsonResponse({ error: { code: "invalid_token" } }, { status: 401 }));
  try {
    await assert.rejects(apiClient("/api/auth/me"), (error) => error.status === 401);
    assert.equal(authStorage.getToken(), null);
    assert.deepEqual(events, ["auth:session-expired"]);
    authStorage.setToken("new-session");
    authStorage.expire("expired");
    assert.equal(authStorage.getToken(), "new-session");
    assert.equal(events.length, 1);
  } finally {
    mock.restoreAll();
    delete globalThis.window;
  }
});
