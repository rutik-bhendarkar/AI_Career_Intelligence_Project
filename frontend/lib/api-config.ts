/** The browser-visible URL is intentionally supplied by deployment configuration. */
export function getApiUrl(): string {
  const raw = process.env.NEXT_PUBLIC_API_URL?.trim();
  const apiUrl = raw?.replace(/\/+$/, "");
  if (!apiUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is required.");
  }
  return apiUrl;
}

/**
 * Join the configured API origin with an API path without producing
 * double slashes or a missing separator (e.g. env with trailing slash).
 */
export function buildApiUrl(path: string): string {
  const base = getApiUrl();
  const suffix = path.startsWith("/") ? path : `/${path}`;
  return `${base}${suffix}`;
}

