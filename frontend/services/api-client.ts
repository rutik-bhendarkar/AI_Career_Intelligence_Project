import { getApiUrl } from "@/lib/api-config";
import { authStorage } from "@/lib/auth-storage";
import type { ApiErrorBody } from "@/types/api";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type RequestOptions = Omit<RequestInit, "body" | "headers"> & {
  body?: unknown;
  headers?: HeadersInit;
  authenticated?: boolean;
  /** Safe GET requests retry transient network/server failures once. */
  retry?: boolean;
};

function isNativeBody(value: unknown): value is BodyInit {
  return (typeof FormData !== "undefined" && value instanceof FormData)
    || (typeof URLSearchParams !== "undefined" && value instanceof URLSearchParams)
    || (typeof Blob !== "undefined" && value instanceof Blob)
    || value instanceof ArrayBuffer;
}

/** Single API entry point: handles URL, JSON, bearer auth, and API errors. */
export async function apiClient<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers, authenticated = true, retry = options.method === undefined || options.method === "GET", ...init } = options;
  const requestHeaders = new Headers(headers);
  requestHeaders.set("Accept", "application/json");

  if (body !== undefined && !isNativeBody(body)) requestHeaders.set("Content-Type", "application/json");
  if (authenticated) {
    const token = authStorage.getToken();
    if (token) requestHeaders.set("Authorization", `Bearer ${token}`);
  }

  let response: Response | undefined;
  let networkError: unknown;
  for (let attempt = 0; attempt < (retry ? 2 : 1); attempt += 1) {
    try {
      response = await fetch(`${getApiUrl()}${path}`, {
        ...init,
        body: body === undefined ? undefined : isNativeBody(body) ? body : JSON.stringify(body),
        headers: requestHeaders,
      });
      if (response.status < 500 || attempt === 1) break;
    } catch (error) {
      networkError = error;
      if (attempt === 1) break;
    }
  }
  if (!response) {
    throw new ApiError(0, "network_error", networkError instanceof Error ? networkError.message : "The API could not be reached. Please retry.");
  }
  if (response.status === 204) return undefined as T;

  const data: unknown = await response.json().catch(() => undefined);
  if (!response.ok) {
    const error = data as Partial<ApiErrorBody> | undefined;
    throw new ApiError(response.status, error?.error?.code ?? "request_failed", error?.error?.message ?? "The request failed.");
  }
  return data as T;
}
