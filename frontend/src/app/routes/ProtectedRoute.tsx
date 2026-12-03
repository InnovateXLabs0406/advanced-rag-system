import { useAuth } from "../../features/auth/AuthProvider";
import { useRouter } from "./router";

export function ProtectedRoute() {
  const { token, isLoading } = useAuth();
  const { navigate } = useRouter();
  if (isLoading) return <main className="centered"><p>Restoring your session…</p></main>;
  if (!token) { navigate("/login"); return null; }
  return null;
}
