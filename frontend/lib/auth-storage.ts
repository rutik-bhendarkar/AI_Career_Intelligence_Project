const ACCESS_TOKEN_KEY = "ai-career.access-token";

function canUseStorage(): boolean {
  return typeof window !== "undefined";
}

export const authStorage = {
  getToken(): string | null {
    return canUseStorage() ? window.localStorage.getItem(ACCESS_TOKEN_KEY) ?? window.sessionStorage.getItem(ACCESS_TOKEN_KEY) : null;
  },

  setToken(token: string, remember = true): void {
    if (!canUseStorage()) return;
    const storage = remember ? window.localStorage : window.sessionStorage;
    const otherStorage = remember ? window.sessionStorage : window.localStorage;
    otherStorage.removeItem(ACCESS_TOKEN_KEY);
    storage.setItem(ACCESS_TOKEN_KEY, token);
  },

  clear(): void {
    if (canUseStorage()) { window.localStorage.removeItem(ACCESS_TOKEN_KEY); window.sessionStorage.removeItem(ACCESS_TOKEN_KEY); }
  },

  expire(token: string | null): void {
    if (token && canUseStorage() && this.getToken() === token) {
      this.clear();
      window.dispatchEvent(new Event("auth:session-expired"));
    }
  },
};
