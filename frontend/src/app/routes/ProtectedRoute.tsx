import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../../features/auth/AuthProvider";
import { LoadingState } from "../ui/LoadingState";

export function ProtectedRoute() {
  const { token, isLoading } = useAuth();
  const location = useLocation();
  if (isLoading) return <LoadingState label="Restoring your session…" />;
  if (!token) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}

export function PublicOnlyRoute() {
  const { token, isLoading } = useAuth();
  if (isLoading) return <LoadingState label="Loading…" />;
  if (token) return <Navigate to="/app" replace />;
  return <Outlet />;
}
