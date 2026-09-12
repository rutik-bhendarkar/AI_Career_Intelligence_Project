export interface UserProfile {
  id: number;
  user_id: number;
  headline: string | null;
  location: string | null;
  current_role: string | null;
  years_experience: number | null;
  education_level: string | null;
  preferred_roles: string[] | null;
  preferred_locations: string[] | null;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  profile: UserProfile | null;
}

export interface Credentials {
  email: string;
  password: string;
}

export interface RegisterPayload extends Credentials {
  full_name: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: "bearer";
  user: User;
}

export type ProfileUpdate = Partial<
  Pick<
    UserProfile,
    | "headline"
    | "location"
    | "current_role"
    | "years_experience"
    | "education_level"
    | "preferred_roles"
    | "preferred_locations"
  >
>;
