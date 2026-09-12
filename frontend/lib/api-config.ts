/** The browser-visible URL is intentionally supplied by deployment configuration. */
export function getApiUrl(): string {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "");
  if (!apiUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is required.");
  }
  return apiUrl;
}
