"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { ApiError } from "../services/api-client";
import { authService } from "../services/auth-service";
import { authStorage } from "./auth-storage";
import type { AuthResponse, Credentials, User } from "../types/auth";

interface AuthState {
  user: User | null;
  isLoading: boolean;
  login(credentials: Credentials, remember?: boolean): Promise<AuthResponse>;
  logout(): Promise<void>;
  refreshUser(): Promise<User | null>;
}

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
    try {
      const currentUser = await authService.currentUser();
      setUser(currentUser);
      return currentUser;
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) void logout();
      throw error;
    }
  }, [logout]);

  useEffect(() => {
    refreshUser().catch(() => undefined).finally(() => setIsLoading(false));
  }, [refreshUser]);

  const login = useCallback(async (credentials: Credentials, remember = true) => {
    const result = await authService.login(credentials);
    authStorage.setToken(result.access_token, remember);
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
