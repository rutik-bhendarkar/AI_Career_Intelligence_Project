import { buildApiUrl } from "@/lib/api-config";
import { authStorage } from "@/lib/auth-storage";
import { guestFallbackMessage, guestServiceUnavailableMessage } from "@/lib/guest-session";
import type { ApiErrorBody } from "@/types/api";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

type RequestOptions = Omit<RequestInit, "body" | "headers" | "signal"> & {
  body?: unknown;
  headers?: HeadersInit;
  authenticated?: boolean;
  /** Safe GET requests retry transient network/server failures once. */
  retry?: boolean;
  /** Per-attempt timeout in milliseconds (defaults to 15000). */
  timeoutMs?: number;
};

function isNativeBody(value: unknown): value is BodyInit {
  return (typeof FormData !== "undefined" && value instanceof FormData)
    || (typeof URLSearchParams !== "undefined" && value instanceof URLSearchParams)
    || (typeof Blob !== "undefined" && value instanceof Blob)
    || value instanceof ArrayBuffer;
}

/** Single API entry point: handles URL, JSON, bearer auth, and API errors. */
export async function apiClient<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers, authenticated = true, retry = options.method === undefined || options.method === "GET", timeoutMs = 15000, ...init } = options;
  const requestHeaders = new Headers(headers);
  requestHeaders.set("Accept", "application/json");

  if (body !== undefined && !isNativeBody(body)) requestHeaders.set("Content-Type", "application/json");
  if (authenticated) {
    const token = authStorage.getToken();
    if (token) requestHeaders.set("Authorization", `Bearer ${token}`);
  }
  // A Guest / Demo session sends no bearer token, so an auth rejection has to be
  // explained in Guest Mode wording instead of surfacing a raw 401.
  const anonymousRequest = !authStorage.getToken();

  const url = buildApiUrl(path);
  let response: Response | undefined;
  let networkError: unknown;
  for (let attempt = 0; attempt < (retry ? 2 : 1); attempt += 1) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      response = await fetch(url, {
        ...init,
        body: body === undefined ? undefined : isNativeBody(body) ? body : JSON.stringify(body),
        headers: requestHeaders,
        signal: controller.signal,
      });
      if (response.status < 500 || attempt === 1) break;
    } catch (error) {
      networkError = error;
      if (attempt === 1) break;
    } finally {
      clearTimeout(timer);
    }
  }
  if (!response) {
    const isTimeout = networkError instanceof Error && networkError.name === "AbortError";
    const message = (anonymousRequest ? guestServiceUnavailableMessage(0, "network_error") : undefined) ?? (isTimeout ? "The request timed out. Please check your connection and retry." : networkError instanceof Error && networkError.message ? networkError.message : "The API could not be reached. Please retry.");
    throw new ApiError(0, "network_error", message);
  }
  if (response.status === 204) return undefined as T;

  const data: unknown = await response.json().catch(() => undefined);
  if (!response.ok) {
    const error = data as Partial<ApiErrorBody> | undefined;
    const code = error?.error?.code ?? "request_failed";
    // Status and code are preserved so callers can still react to the real failure.
    const guestMessage = anonymousRequest ? guestFallbackMessage(response.status, code) ?? guestServiceUnavailableMessage(response.status, code) : undefined;
    throw new ApiError(response.status, code, guestMessage ?? error?.error?.message ?? "The request failed.");
  }
  return data as T;
}

