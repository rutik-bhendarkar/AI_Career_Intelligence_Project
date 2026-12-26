"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { authService } from "../services/auth-service";
import { authStorage } from "./auth-storage";
import { assertValidAuthResponse, loginErrorMessage, normalizeLoginPayload } from "./auth-helpers";
import type { AuthResponse, Credentials, User } from "../types/auth";

interface AuthState {
  user: User | null;
  isLoading: boolean;
  login(credentials: Credentials, remember?: boolean): Promise<AuthResponse>;
  logout(): Promise<void>;
  refreshUser(): Promise<User | null>;
}

export { assertValidAuthResponse, loginErrorMessage, normalizeLoginPayload };

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const logout = useCallback(async () => {
    try {
      if (authStorage.getToken()) await authService.logout();
    } catch {
      // Local removal is still necessary when the device is offline.
    } finally {
    authStorage.clear();
    setUser(null);
    }
  }, []);

  const refreshUser = useCallback(async (): Promise<User | null> => {
    if (!authStorage.getToken()) {
      setUser(null);
      return null;
    }
    const currentUser = await authService.currentUser();
    setUser(currentUser);
    return currentUser;
  }, []);

  useEffect(() => {
    const expire = () => setUser(null);
    window.addEventListener("auth:session-expired", expire);
    return () => window.removeEventListener("auth:session-expired", expire);
  }, []);

  useEffect(() => {
    refreshUser().catch(() => undefined).finally(() => setIsLoading(false));
  }, [refreshUser]);

  const login = useCallback(async (credentials: Credentials, remember = true) => {
    const payload = normalizeLoginPayload(credentials);
    if (!payload.email) throw new Error("Please enter your email address.");
    if (!payload.password) throw new Error("Please enter your password.");
    const result = await authService.login(payload);
    assertValidAuthResponse(result);
    authStorage.setToken(result.access_token, remember);
    // Read back to guarantee subsequent authenticated requests actually send it.
    if (authStorage.getToken() !== result.access_token) {
      throw new Error("The session could not be saved in this browser. Please allow site storage and try again.");
    }
    setUser(result.user);
    return result;
  }, []);

  const value = useMemo(() => ({ user, isLoading, login, logout, refreshUser }), [user, isLoading, login, logout, refreshUser]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider.");
  return context;
}

