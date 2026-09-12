import { apiClient } from "./api-client";
import type { AuthResponse, Credentials, ProfileUpdate, RegisterPayload, User, UserProfile } from "@/types/auth";

export const authService = {
  register(payload: RegisterPayload): Promise<User> {
    return apiClient<User>("/api/auth/register", { method: "POST", body: payload, authenticated: false });
  },

  login(payload: Credentials): Promise<AuthResponse> {
    return apiClient<AuthResponse>("/api/auth/login", { method: "POST", body: payload, authenticated: false });
  },

  currentUser(): Promise<User> {
    return apiClient<User>("/api/auth/me");
  },

  logout(): Promise<void> {
    return apiClient<void>("/api/auth/logout", { method: "POST", retry: false });
  },

  updateProfile(payload: ProfileUpdate): Promise<UserProfile> {
    return apiClient<UserProfile>("/api/auth/profile", { method: "PUT", body: payload });
  },
};
