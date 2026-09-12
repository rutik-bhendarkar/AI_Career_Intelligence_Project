import type { Credentials, AuthResponse } from "../types/auth";

/** Normalize login input exactly as the backend expects it. */
export function normalizeLoginPayload(credentials: Credentials): Credentials {
  return { email: credentials.email.trim().toLowerCase(), password: credentials.password };
}

/** Validate the backend login response shape before trusting/storing it. */
export function assertValidAuthResponse(result: unknown): asserts result is AuthResponse {
  if (
    !result ||
    typeof (result as AuthResponse).access_token !== "string" ||
    !(result as AuthResponse).access_token ||
    !(result as AuthResponse).user
  ) {
    throw new Error("The login response was invalid. Please try again.");
  }
}

/**
 * User-visible message for any login failure (API, network, or timeout).
 * Takes the error class name so this helper stays import-free (no JSX/React).
 */
export function loginErrorMessage(reason: unknown): string {
  if (
    reason &&
    typeof reason === "object" &&
    (reason as { name?: unknown }).name === "ApiError" &&
    typeof (reason as { message?: unknown }).message === "string"
  ) {
    return (reason as { message: string }).message;
  }
  return reason instanceof Error ? reason.message : "Unable to complete that request. Please try again.";
}
