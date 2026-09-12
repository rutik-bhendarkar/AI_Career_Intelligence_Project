import { AuthCard } from "@/components/auth/auth-card";
import { ThemeToggle } from "@/components/layout/theme-toggle";

export default function SignupPage() { return <main className="grid min-h-screen place-items-center bg-canvas p-4"><div className="absolute right-5 top-5"><ThemeToggle /></div><AuthCard mode="signup" /></main>; }
